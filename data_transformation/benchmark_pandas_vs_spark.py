"""
Pandas vs. PySpark benchmark on the SAME data and SAME aggregation.

This does not fabricate results -- it prints real wall-clock timings from
whatever ClinVar silver data exists locally when you run it. At the dev tier
(CLINVAR_MAX_ROWS default, a few hundred thousand rows), expect Spark to be
SLOWER than pandas -- that's the honest, expected result, not a bug. Spark's
JVM startup and task-scheduling overhead is roughly fixed regardless of data
size, so it only pays off once a single machine's memory or single-threaded
pandas becomes the actual bottleneck (the "scale-demo tier" from Phase 0 --
set CLINVAR_MAX_ROWS empty in .env to approach that scale and re-run this).

Run this yourself and record the real numbers in
docs/architecture/spark_design.md -- do not copy numbers from this docstring,
there are none here on purpose.
"""

from __future__ import annotations

import time

import pandas as pd

from data_ingestion.config import settings


def benchmark_pandas() -> tuple[float, int]:
    silver_dir = settings.silver_root / "clinvar"
    start = time.perf_counter()
    df = pd.read_parquet(silver_dir)
    result = (
        df.groupby("gene_symbol")
        .agg(
            pathogenic_count=("clinical_significance", lambda s: s.str.contains("Pathogenic").sum()),
            total_variants=("variation_id", "count"),
        )
        .reset_index()
    )
    elapsed = time.perf_counter() - start
    return elapsed, len(result)


def benchmark_spark() -> tuple[float, int]:
    from pyspark.sql import functions as F

    from data_transformation.spark_session import get_spark_session

    start = time.perf_counter()
    spark = get_spark_session("benchmark")
    try:
        df = spark.read.parquet(str(settings.silver_root / "clinvar"))
        result = df.groupBy("gene_symbol").agg(
            F.sum(F.when(F.col("clinical_significance").contains("Pathogenic"), 1).otherwise(0))
            .alias("pathogenic_count"),
            F.count("*").alias("total_variants"),
        )
        row_count = result.count()  # force evaluation -- Spark is lazy otherwise
    finally:
        spark.stop()
    elapsed = time.perf_counter() - start
    return elapsed, row_count


def main() -> None:
    silver_dir = settings.silver_root / "clinvar"
    if not silver_dir.exists():
        print(f"No ClinVar silver data at {silver_dir} -- run Phases 4-5 first.")
        return

    print("Running pandas benchmark...")
    pandas_time, pandas_rows = benchmark_pandas()
    print(f"  pandas: {pandas_time:.3f}s, {pandas_rows} gene groups")

    print("Running Spark benchmark (includes JVM/session startup cost)...")
    spark_time, spark_rows = benchmark_spark()
    print(f"  spark:  {spark_time:.3f}s, {spark_rows} gene groups")

    assert pandas_rows == spark_rows, "Result row counts differ -- something is wrong, don't trust the timings"

    faster = "pandas" if pandas_time < spark_time else "Spark"
    print(f"\n{faster} was faster on this run, on this data size.")
    print(
        "If pandas won: expected at dev-tier row counts -- Spark's fixed "
        "overhead dominates. Re-run with CLINVAR_MAX_ROWS unset (full ClinVar "
        "file) to see whether the crossover point favors Spark at real scale."
    )


if __name__ == "__main__":
    main()
