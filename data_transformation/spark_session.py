"""
Shared SparkSession factory.

Two settings worth explaining rather than leaving as magic numbers:
  - spark.sql.shuffle.partitions=8: Spark's default (200) is tuned for a
    multi-node cluster shuffling large data. On a single laptop core count,
    200 tiny partitions just means 200x task-scheduling overhead for no
    parallelism benefit. 8 is sized for local dev; a real cluster deployment
    (Phase 19) would tune this back up based on actual executor count.
  - local[*]: uses all local cores. Fine for this project's scale; a real
    cluster would replace this master URL, nothing else in the job code changes.
"""

from __future__ import annotations

import os

from pyspark.sql import SparkSession

from data_ingestion.config import settings


def get_spark_session(app_name: str) -> SparkSession:
    return (
        SparkSession.builder
        .appName(app_name)
        .master(os.getenv("SPARK_MASTER", "local[*]"))
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.driver.memory", "2g")
        .config("spark.sql.parquet.compression.codec", "snappy")
        .getOrCreate()
    )


__all__ = ["get_spark_session", "settings"]
