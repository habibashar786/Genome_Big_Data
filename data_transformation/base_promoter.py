"""
Shared base class for bronze -> silver promotion.

Why this exists as a base class (mirrors data_ingestion/base.py's pattern):
every source needs the same three things when moving from bronze to silver --
schema validation against a required-column contract, deduplication, and a
lineage record (which bronze partition fed this silver write, how many rows
went in vs. out, and why). Concrete promoters only need to say which columns
are required, how to deduplicate, and optionally override `transform()` for
source-specific type casting.

This is deliberately pandas, not Spark. Spark is introduced in Phase 7 for
genuinely large, join-heavy, or wide-matrix workloads (GTEx's melt in
particular). The bronze->silver promotion here is schema/quality plumbing,
not a distributed-processing exercise -- using Spark for it here would be
exactly the kind of "Spark reading one small CSV" the project explicitly
avoids. The SAME partitioning and lineage conventions defined here are what
Phase 7's Spark jobs will also follow.
"""

from __future__ import annotations

import json
import logging
import shutil
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from data_ingestion.config import settings

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)


class BaseSilverPromoter(ABC):
    source_name: str  # must match the bronze/<source_name>/ directory
    required_columns: tuple[str, ...] = ()
    partition_columns: tuple[str, ...] = ()
    dedup_subset: tuple[str, ...] | None = None

    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Override for source-specific type casting. Default: no-op.
        This is where "conformed" happens -- NOT joins or aggregations
        (that's gold/Phase 7's job)."""
        return df

    def _latest_bronze_partition(self) -> Path:
        source_root = settings.bronze_root / self.source_name
        if not source_root.exists():
            raise FileNotFoundError(
                f"No bronze data found at {source_root}. Run the Phase 4 "
                f"ingestor for '{self.source_name}' first."
            )
        partitions = sorted(p for p in source_root.iterdir() if p.is_dir())
        if not partitions:
            raise FileNotFoundError(f"{source_root} exists but has no ingestion_date partitions.")
        return partitions[-1]  # ingestion_date=YYYY-MM-DD sorts chronologically as strings

    def run(self) -> Path:
        bronze_partition = self._latest_bronze_partition()
        bronze_file = bronze_partition / f"{self.source_name}.parquet"
        self.logger.info("Reading bronze: %s", bronze_file)
        df = pd.read_parquet(bronze_file)
        rows_in = len(df)

        missing = set(self.required_columns) - set(df.columns)
        if missing:
            raise ValueError(
                f"[{self.source_name}] bronze data is missing required columns "
                f"for silver promotion: {sorted(missing)}. Bronze schema may have "
                "drifted from what this promoter expects."
            )

        df = self.transform(df)

        rows_after_transform = len(df)
        if self.dedup_subset:
            df = df.drop_duplicates(subset=list(self.dedup_subset))
        rows_after_dedup = len(df)

        promoted_at = datetime.now(timezone.utc)
        silver_dir = settings.silver_root / self.source_name
        # Partitioned writes (pyarrow's dataset writer) generate uniquely
        # named files per run and never clear prior ones -- without this,
        # every rerun of the pipeline silently accumulates duplicate data
        # on top of the previous run's output. Clearing first makes silver
        # promotion idempotent: rerunning always reflects only the latest
        # bronze partition, never a superset of every run ever performed.
        if silver_dir.exists():
            shutil.rmtree(silver_dir)
        silver_dir.mkdir(parents=True, exist_ok=True)

        if self.partition_columns:
            df.to_parquet(
                silver_dir, index=False, compression="snappy",
                partition_cols=list(self.partition_columns),
            )
            data_path = silver_dir
        else:
            data_path = silver_dir / f"{self.source_name}.parquet"
            df.to_parquet(data_path, index=False, compression="snappy")

        lineage = {
            "source_name": self.source_name,
            "promoted_at_utc": promoted_at.isoformat(),
            "source_bronze_path": str(bronze_file),
            "rows_in": rows_in,
            "rows_after_transform": rows_after_transform,
            "rows_dropped_as_duplicates": rows_after_transform - rows_after_dedup,
            "rows_out": rows_after_dedup,
            "partition_columns": list(self.partition_columns),
            "dedup_subset": list(self.dedup_subset) if self.dedup_subset else None,
        }
        lineage_path = silver_dir / "_lineage.json"
        lineage_path.write_text(json.dumps(lineage, indent=2))

        self.logger.info(
            "Promoted %s: %s rows in -> %s rows out (%s duplicates dropped)",
            self.source_name, rows_in, rows_after_dedup, rows_after_transform - rows_after_dedup,
        )
        return data_path
