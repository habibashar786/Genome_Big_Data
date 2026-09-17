"""
Shared base class for all GenomeFlow source ingestors.

Why a base class: every ingestor (Ensembl, ClinVar, cBioPortal, GTEx) needs the
same three things — structured logging, a consistent bronze write path, and a
metadata sidecar recording provenance (source, retrieval time, row count,
reference build). Putting that here means each concrete ingestor only has to
implement "how do I fetch this specific source", not "how do I write to the lake".
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from data_ingestion.config import settings

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


class BaseIngestor(ABC):
    """
    Subclass this for each source. Required:
      - `source_name`: short slug used in bronze paths (e.g. "ensembl", "clinvar")
      - `fetch()`: returns a pandas DataFrame of the raw, un-transformed records

    Do not clean, join, or reshape data here — that belongs in Phase 5/7
    (silver transformation). Bronze is a faithful, minimally-modified copy
    of the source, plus provenance metadata.
    """

    source_name: str

    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    @abstractmethod
    def fetch(self) -> pd.DataFrame:
        """Fetch raw records from the source. Must not raise on empty results —
        return an empty DataFrame and let `run()` decide whether that's an error."""
        raise NotImplementedError

    def run(self) -> Path:
        """Fetch, validate non-empty, write to bronze, write metadata sidecar."""
        self.logger.info("Starting ingestion for source=%s", self.source_name)
        df = self.fetch()

        if df.empty:
            raise ValueError(
                f"[{self.source_name}] fetch() returned an empty DataFrame — "
                "refusing to write an empty bronze partition. Check network "
                "access and the source endpoint before re-running."
            )

        ingestion_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        partition_dir = settings.bronze_root / self.source_name / f"ingestion_date={ingestion_date}"
        partition_dir.mkdir(parents=True, exist_ok=True)

        data_path = partition_dir / f"{self.source_name}.parquet"
        df.to_parquet(data_path, index=False, compression="snappy")

        metadata = self._build_metadata(df, data_path)
        metadata_path = partition_dir / "_metadata.json"
        metadata_path.write_text(json.dumps(metadata, indent=2))

        self.logger.info(
            "Wrote %s rows to %s (metadata at %s)", len(df), data_path, metadata_path
        )
        return data_path

    def _build_metadata(self, df: pd.DataFrame, data_path: Path) -> dict[str, Any]:
        return {
            "source_name": self.source_name,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": list(df.columns),
            "output_path": str(data_path),
        }
