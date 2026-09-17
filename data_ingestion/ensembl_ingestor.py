"""
Ensembl gene reference ingestor.

Fetches the gene reference table (Ensembl gene ID, symbol, chromosome,
start/end coordinates, strand, biotype) via the public Ensembl BioMart REST
endpoint. This is chosen as the FIRST connector to build because it is the
simplest source (single bulk request, no pagination, no auth, no streaming)
and because dim_gene is a dependency for every other fact table later on —
building it first lets Phase 6+ join against something real.

Source: https://www.ensembl.org/biomart/martservice (public, no auth required)
Reference build: GRCh38 (Ensembl's current default build — matches the
project-wide GRCh38 standardization decided in Phase 2).
"""

from __future__ import annotations

import io
from xml.sax.saxutils import escape

import pandas as pd
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from data_ingestion.base import BaseIngestor
from data_ingestion.config import settings

_ATTRIBUTES = [
    "ensembl_gene_id",
    "external_gene_name",
    "chromosome_name",
    "start_position",
    "end_position",
    "strand",
    "gene_biotype",
]

# Only the 22 autosomes + X/Y/MT — filters out unplaced scaffolds/patches,
# which BioMart otherwise includes and which have no analytical value here.
_VALID_CHROMOSOMES = {str(i) for i in range(1, 23)} | {"X", "Y", "MT"}

_BIOMART_QUERY_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE Query>
<Query virtualSchemaName="default" formatter="TSV" header="1" uniqueRows="1" datasetConfigVersion="0.6">
    <Dataset name="hsapiens_gene_ensembl" interface="default">
        {attribute_tags}
    </Dataset>
</Query>"""


class EnsemblGeneReferenceIngestor(BaseIngestor):
    source_name = "ensembl"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=20))
    def _query_biomart(self) -> str:
        attribute_tags = "\n        ".join(
            f'<Attribute name="{escape(attr)}" />' for attr in _ATTRIBUTES
        )
        query_xml = _BIOMART_QUERY_TEMPLATE.format(attribute_tags=attribute_tags)

        url = f"{settings.ensembl_rest_base_url.replace('rest.ensembl.org', 'www.ensembl.org')}/biomart/martservice"
        self.logger.info("Querying Ensembl BioMart: %s", url)
        response = requests.get(url, params={"query": query_xml}, timeout=120)
        response.raise_for_status()

        # BioMart returns an HTML error page (200 OK) instead of TSV when the
        # query itself is malformed — a plain status-code check would miss this.
        if response.text.lstrip().lower().startswith(("<!doctype html", "<html")):
            raise ValueError(
                "BioMart returned an HTML page instead of TSV — the query was "
                "likely rejected. First 300 chars of response: "
                f"{response.text[:300]!r}"
            )
        return response.text

    def fetch(self) -> pd.DataFrame:
        raw_tsv = self._query_biomart()
        df = pd.read_csv(io.StringIO(raw_tsv), sep="\t")

        # BioMart column names vary slightly by attribute order; normalize explicitly
        # instead of trusting positional order.
        rename_map = {
            "Gene stable ID": "ensembl_gene_id",
            "Gene name": "gene_symbol",
            "Chromosome/scaffold name": "chromosome",
            "Gene start (bp)": "start_position",
            "Gene end (bp)": "end_position",
            "Strand": "strand",
            "Gene type": "gene_biotype",
        }
        df = df.rename(columns=rename_map)

        before = len(df)
        df = df[df["chromosome"].astype(str).isin(_VALID_CHROMOSOMES)].copy()
        dropped = before - len(df)
        if dropped:
            self.logger.info(
                "Dropped %s rows on unplaced scaffolds/patches (kept chr 1-22, X, Y, MT)",
                dropped,
            )

        df["reference_build"] = "GRCh38"
        return df.reset_index(drop=True)


if __name__ == "__main__":
    ingestor = EnsemblGeneReferenceIngestor()
    output_path = ingestor.run()
    print(f"Done. Bronze file written to: {output_path}")
