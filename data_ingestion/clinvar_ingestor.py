"""
ClinVar variant clinical-significance ingestor.

Source: NCBI's bulk tab-delimited variant_summary.txt.gz (public, no auth).
https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz

Why this file and not the VCF: variant_summary.txt.gz already carries
VCF-normalized coordinates (PositionVCF/ReferenceAlleleVCF/AlternateAlleleVCF)
alongside the clinical significance and review status in one flat table —
one HTTP download instead of parsing nested VCF INFO fields for this
connector. The VCF itself becomes relevant again in Phase 8 (Kafka), where
we simulate per-record "new submission" events from this same source.

Reference build: the raw file contains BOTH GRCh37 and GRCh38 rows (an
"Assembly" column distinguishes them) for the same variants. Per the Phase 2
decision to standardize on GRCh38 project-wide, we filter to Assembly ==
"GRCh38" here at the connector level — this is a scope decision (which rows
belong in our system), not a cleaning operation on the values themselves.

Dev-tier control: this file is large (multi-million rows, hundreds of MB
compressed). CLINVAR_MAX_ROWS (see .env) caps how many GRCh38 rows we keep
locally so iteration stays fast; set it empty to ingest the full file.
"""

from __future__ import annotations

import pandas as pd
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from data_ingestion.base import BaseIngestor
from data_ingestion.config import settings

_CHUNK_SIZE = 50_000

# Raw source column -> our system's naming convention. We rename but do not
# retype or drop rows beyond the Assembly/coordinate filters below — full
# type casting and null handling is Phase 5/10's job (silver + quality gate).
_RENAME_MAP = {
    "VariationID": "variation_id",
    "Type": "variant_type",
    "GeneSymbol": "gene_symbol",
    "ClinicalSignificance": "clinical_significance",
    "ClinSigSimple": "clin_sig_simple",
    "ReviewStatus": "review_status",
    "PhenotypeList": "phenotype_list",
    "RS# (dbSNP)": "rsid",
    "Assembly": "reference_build",
    "Chromosome": "chromosome",
    "PositionVCF": "position_vcf",
    "ReferenceAlleleVCF": "ref_allele_vcf",
    "AlternateAlleleVCF": "alt_allele_vcf",
    "NumberSubmitters": "number_submitters",
    "LastEvaluated": "last_evaluated",
}


class ClinVarIngestor(BaseIngestor):
    source_name = "clinvar"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
    def _open_stream(self) -> requests.Response:
        self.logger.info("Requesting ClinVar variant_summary from %s", settings.clinvar_variant_summary_url)
        response = requests.get(settings.clinvar_variant_summary_url, stream=True, timeout=120)
        response.raise_for_status()
        return response

    def fetch(self) -> pd.DataFrame:
        response = self._open_stream()

        # Read gzip-compressed TSV in chunks straight from the response stream —
        # avoids materializing the full multi-hundred-MB file in memory before
        # we've even applied the GRCh38 filter.
        reader = pd.read_csv(
            response.raw,
            sep="\t",
            compression="gzip",
            dtype=str,
            chunksize=_CHUNK_SIZE,
            low_memory=False,
            on_bad_lines="skip",
        )

        kept_chunks: list[pd.DataFrame] = []
        total_kept = 0
        max_rows = settings.clinvar_max_rows

        for i, chunk in enumerate(reader):
            missing_cols = set(_RENAME_MAP) - set(chunk.columns)
            if i == 0 and missing_cols:
                raise ValueError(
                    f"ClinVar file is missing expected columns: {sorted(missing_cols)}. "
                    "NCBI may have changed the file schema — check the source before proceeding."
                )

            grch38_chunk = chunk[chunk["Assembly"] == "GRCh38"]
            if not grch38_chunk.empty:
                kept_chunks.append(grch38_chunk)
                total_kept += len(grch38_chunk)

            if max_rows is not None and total_kept >= max_rows:
                self.logger.info(
                    "Reached CLINVAR_MAX_ROWS=%s (dev-tier cap) after %s source chunks — stopping early. "
                    "Set CLINVAR_MAX_ROWS empty in .env to ingest the full file.",
                    max_rows, i + 1,
                )
                break

        if not kept_chunks:
            return pd.DataFrame()

        df = pd.concat(kept_chunks, ignore_index=True)
        if max_rows is not None:
            df = df.head(max_rows)

        optional = {'GeneID': 'ncbi_gene_ids', 'HGNC_ID': 'hgnc_ids', 'Start': 'start_grch38', 'Stop': 'stop_grch38'}
        available = {name: target for name, target in optional.items() if name in df.columns}
        df = df[[*list(_RENAME_MAP), *available]].rename(columns={**_RENAME_MAP, **available})
        return df.reset_index(drop=True)


if __name__ == "__main__":
    ingestor = ClinVarIngestor()
    output_path = ingestor.run()
    print(f"Done. Bronze file written to: {output_path}")
