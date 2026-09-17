"""
GTEx gene expression ingestor.

Source: GTEx v8 public bulk RNA-seq TPM matrices (public, no auth, no dbGaP
application needed -- that requirement applies only to the protected
individual-level genotype/WGS data, which this project never touches).

Two file modes, chosen at ingestion time via GTEX_FILE_MODE:
  - "median_by_tissue" (default): ~18MB, 56.2k genes x 54 tissues, median TPM
    per tissue. Small enough to read and write on any laptop -- this is what
    local development actually runs against.
  - "full_per_sample": 1.63GB, 56.2k genes x ~17.4k individual samples. This is
    GTEx's real per-sample matrix and the one that genuinely justifies Spark's
    wide-to-long melt in Phase 7 at scale. Reading a matrix this wide into a
    single pandas DataFrame can require several GB of RAM even before any
    transformation -- attempt this mode only on a machine with enough memory,
    per the Phase 0 volume-strategy decision (dev tier vs. scale-demo tier).

We deliberately do NOT melt wide-to-long here. Bronze should stay a faithful
copy of the source shape; the wide-to-long reshape is Phase 5/7's job (and
is exactly the operation used to justify PySpark over pandas there).

GCT file format note: GTEx's .gct files have two header lines before the
real TSV header (a version tag, then "<n_genes>\t<n_columns>") -- these must
be skipped or pandas will misread the column count.
"""

from __future__ import annotations

import re

import pandas as pd
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from data_ingestion.base import BaseIngestor
from data_ingestion.config import settings

_VALID_MODES = {"median_by_tissue", "full_per_sample"}
_VERSION_SUFFIX_RE = re.compile(r"\.\d+$")


class GTExExpressionIngestor(BaseIngestor):
    source_name = "gtex_expression"

    def __init__(self) -> None:
        super().__init__()
        if settings.gtex_file_mode not in _VALID_MODES:
            raise ValueError(
                f"GTEX_FILE_MODE={settings.gtex_file_mode!r} is not one of {_VALID_MODES}"
            )

    @property
    def _source_url(self) -> str:
        return (
            settings.gtex_full_tpm_url
            if settings.gtex_file_mode == "full_per_sample"
            else settings.gtex_median_tpm_url
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
    def _open_stream(self) -> requests.Response:
        url = self._source_url
        self.logger.info("Requesting GTEx TPM matrix (mode=%s): %s", settings.gtex_file_mode, url)
        if settings.gtex_file_mode == "full_per_sample":
            self.logger.warning(
                "full_per_sample mode: downloading a 1.63GB file and parsing a "
                "56.2k x ~17.4k matrix. This can take a long time and several GB "
                "of RAM. Interrupt and switch back to median_by_tissue if needed."
            )
        response = requests.get(url, stream=True, timeout=300)
        response.raise_for_status()
        return response

    def fetch(self) -> pd.DataFrame:
        response = self._open_stream()

        # GCT format: line 1 = "#1.2" version tag, line 2 = "<rows>\t<cols>" dims.
        # Real header (Name, Description, <tissue/sample columns...>) is line 3.
        df = pd.read_csv(
            response.raw,
            sep="\t",
            compression="gzip",
            skiprows=2,
        )

        if "Name" not in df.columns or "Description" not in df.columns:
            raise ValueError(
                "GTEx file did not parse as expected -- missing 'Name'/'Description' "
                f"columns. Got columns: {list(df.columns)[:5]}... "
                "GTEx may have changed the GCT format; check the source file."
            )

        df = df.rename(columns={"Name": "ensembl_gene_id_versioned", "Description": "gene_symbol"})
        # GTEx ships versioned Ensembl IDs (e.g. "ENSG00000141510.11"); strip the
        # version suffix so this joins cleanly against the Ensembl dim_gene table,
        # which does not carry version numbers.
        df.insert(
            1,
            "ensembl_gene_id",
            df["ensembl_gene_id_versioned"].str.replace(_VERSION_SUFFIX_RE, "", regex=True),
        )
        df["reference_build"] = "GRCh38"
        df["gtex_file_mode"] = settings.gtex_file_mode

        return df


if __name__ == "__main__":
    ingestor = GTExExpressionIngestor()
    output_path = ingestor.run()
    print(f"Done. Bronze file written to: {output_path}")
