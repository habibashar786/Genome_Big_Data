"""
Shared configuration for GenomeFlow ingestion.

Centralizing config here means every ingestor reads paths and endpoints
the same way — no hardcoded URLs or paths scattered across connector files.
Values come from environment variables (via .env), never hardcoded secrets.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Repository root = two levels up from this file (data_ingestion/config.py -> repo root)
REPO_ROOT = Path(__file__).resolve().parent.parent
_configured_data_lake_root = Path(os.getenv("GENOMEFLOW_DATA_LAKE_ROOT", "./data_lake"))
DATA_LAKE_ROOT = (
    _configured_data_lake_root
    if _configured_data_lake_root.is_absolute()
    else REPO_ROOT / _configured_data_lake_root
)


@dataclass(frozen=True)
class Settings:
    data_lake_root: Path = DATA_LAKE_ROOT
    ensembl_rest_base_url: str = os.getenv("ENSEMBL_REST_BASE_URL", "https://rest.ensembl.org")
    ncbi_api_key: str = os.getenv("NCBI_API_KEY", "")
    clinvar_variant_summary_url: str = os.getenv(
        "CLINVAR_VARIANT_SUMMARY_URL",
        "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz",
    )
    clinvar_max_rows: int | None = (
        int(os.getenv("CLINVAR_MAX_ROWS")) if os.getenv("CLINVAR_MAX_ROWS") else None
    )
    cbioportal_api_base_url: str = os.getenv("CBIOPORTAL_API_BASE_URL", "https://www.cbioportal.org/api")
    cbioportal_study_ids: tuple[str, ...] = tuple(
        s.strip()
        for s in os.getenv(
            "CBIOPORTAL_STUDY_IDS",
            "brca_tcga_pan_can_atlas_2018,luad_tcga_pan_can_atlas_2018,gbm_tcga_pan_can_atlas_2018",
        ).split(",")
        if s.strip()
    )
    cbioportal_gene_panel: tuple[str, ...] = tuple(
        s.strip()
        for s in os.getenv(
            "CBIOPORTAL_GENE_PANEL",
            "TP53,PIK3CA,BRCA1,BRCA2,PTEN,EGFR,KRAS,APC,MYC,RB1",
        ).split(",")
        if s.strip()
    )
    gtex_bulk_base_url: str = os.getenv("GTEX_BULK_BASE_URL", "https://storage.googleapis.com/adult-gtex/bulk-gex/v8")
    # "median_by_tissue" (~18MB, 56.2k genes x 54 tissues) is the practical local-dev
    # default. "full_per_sample" (1.63GB, 56.2k genes x ~17.4k samples) is GTEx's real
    # per-sample matrix -- the file that actually justifies Spark's melt/pivot at scale
    # (Phase 7); set GTEX_FILE_MODE=full_per_sample to attempt it, memory permitting.
    gtex_file_mode: str = os.getenv("GTEX_FILE_MODE", "median_by_tissue")
    # Both derived from gtex_bulk_base_url so a single .env override (or the
    # bucket moving again) only needs to change in one place. GTEX_MEDIAN_TPM_URL
    # and GTEX_FULL_TPM_URL remain available as full overrides for either file
    # individually. NOTE: the median-TPM file used to live at the older
    # gtex_analysis_v8 bucket (storage.googleapis.com/gtex_analysis_v8/rna_seq_data/...),
    # which returns 404 as of this writing -- GTEx consolidated both files under
    # adult-gtex/bulk-gex/v8/rna-seq/, confirmed against the live bucket.
    gtex_median_tpm_url: str = os.getenv(
        "GTEX_MEDIAN_TPM_URL",
        f"{gtex_bulk_base_url}/rna-seq/"
        "GTEx_Analysis_2017-06-05_v8_RNASeQCv1.1.9_gene_median_tpm.gct.gz",
    )
    gtex_full_tpm_url: str = os.getenv(
        "GTEX_FULL_TPM_URL",
        f"{gtex_bulk_base_url}/rna-seq/"
        "GTEx_Analysis_2017-06-05_v8_RNASeQCv1.1.9_gene_tpm.gct.gz",
    )
    log_level: str = os.getenv("GENOMEFLOW_LOG_LEVEL", "INFO")
    # Optional: postgres+psycopg2://user:pass@host:port/dbname -- only used if set.
    # Postgres itself isn't containerized until Phase 16; until then gold_builder.py
    # writes gold as Parquet regardless of whether this is set.
    database_url: str = os.getenv("DATABASE_URL", "")
    # Kafka (Phase 8) -- no broker is containerized until Phase 16; see
    # infrastructure/docker/kafka-dev-single-broker.docker-compose.yml for an
    # early, standalone way to test this phase before then.
    kafka_bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    kafka_variant_topic: str = os.getenv("KAFKA_VARIANT_TOPIC", "clinvar_variant_events")
    kafka_dlq_topic: str = os.getenv("KAFKA_DLQ_TOPIC", "clinvar_dlq")
    kafka_bronze_writer_group: str = os.getenv("KAFKA_BRONZE_WRITER_GROUP", "clinvar_bronze_writer_group")
    kafka_alert_group: str = os.getenv("KAFKA_ALERT_GROUP", "clinvar_alert_group")

    @property
    def bronze_root(self) -> Path:
        return self.data_lake_root / "bronze"

    @property
    def silver_root(self) -> Path:
        return self.data_lake_root / "silver"

    @property
    def gold_root(self) -> Path:
        return self.data_lake_root / "gold"


settings = Settings()
