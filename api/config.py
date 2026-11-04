"""
GenomeFlow API Configuration Settings — Phase 14.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class APISettings(BaseSettings):
    """FastAPI application configuration settings."""

    model_config = SettingsConfigDict(env_prefix="GENOMEFLOW_", env_file=".env", extra="ignore")

    app_name: str = "GenomeFlow Genomic Analytics & Inference API"
    app_version: str = "1.0.0"
    api_prefix: str = "/api/v1"

    gold_root: Path = Field(default_factory=lambda: PROJECT_ROOT / "data_lake" / "gold")
    analytics_root: Path = Field(default_factory=lambda: PROJECT_ROOT / "data_lake" / "gold" / "analytics")
    model_dir: Path = Field(default_factory=lambda: PROJECT_ROOT / "data_lake" / "gold" / "ml_models")
    research_model_dir: Path | None = None
    context_review_dir: Path | None = None
    context_review_manifest_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    context_review_locus_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    biological_evidence_dir: Path | None = None
    biological_evidence_manifest_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")

    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    trusted_hosts: list[str] = ["localhost", "127.0.0.1", "api", "testserver"]
    enable_api_docs: bool = True
    enable_hsts: bool = False

    disclaimer: str = (
        "GenomeFlow predictions and analytical summaries reflect statistical correlation "
        "within public/synthetic genomic datasets. They MUST NOT be interpreted as clinical diagnosis "
        "or biological causation."
    )


api_settings = APISettings()
