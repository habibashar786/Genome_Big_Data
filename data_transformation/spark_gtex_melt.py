"""
Spark job: melt GTEx's full_per_sample wide expression matrix (56.2k genes x
~17.4k sample columns) into a long fact_expression table.

Why RDD flatMap instead of a DataFrame melt/stack: Spark's DataFrame API
(including the SQL `stack()` function) builds a query plan with one
expression PER output column being unpivoted. At ~17,400 sample columns, the
Catalyst optimizer's plan-analysis time becomes the bottleneck, not the actual
data processing -- this is a real, documented Spark limitation on extremely
wide schemas, not a hypothetical one. Falling back to `df.rdd.flatMap(...)`
sidesteps Catalyst entirely for the unpivot: each row is handled by plain
Python row-wise, which scales with row count (56.2k) rather than column count
(17.4k) driving planner overhead. This is a genuine trade-off worth naming
explicitly in an interview: DataFrame API is preferred by default; RDD is the
right tool specifically when a transformation's shape defeats Catalyst.

Partitioning note: do NOT partition the output by gene_symbol or
ensembl_gene_id directly -- with 56.2k distinct genes that creates 56.2k
tiny output files (the classic Spark "small files problem"). Instead we
hash-bucket into a fixed, small number of partitions.
"""

from __future__ import annotations

from pyspark.sql import Row
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

from data_transformation.spark_session import get_spark_session, settings

_ID_COLS = {"ensembl_gene_id", "ensembl_gene_id_versioned", "gene_symbol", "reference_build", "gtex_file_mode"}
_OUTPUT_BUCKETS = 16
_LONG_SCHEMA = StructType([
    StructField("ensembl_gene_id", StringType()),
    StructField("gene_symbol", StringType()),
    StructField("sample_id", StringType()),
    StructField("tpm_value", DoubleType()),
])


def melt_wide_to_long(df, spark):
    sample_cols = [c for c in df.columns if c not in _ID_COLS]
    if not sample_cols:
        raise ValueError("No sample columns found -- did the id-column set change upstream?")
    sample_cols_broadcast = spark.sparkContext.broadcast(sample_cols)

    def _melt_row(row: Row):
        d = row.asDict()
        gene_id = d["ensembl_gene_id"]
        gene_symbol = d["gene_symbol"]
        for sample_id in sample_cols_broadcast.value:
            value = d.get(sample_id)
            if value is not None:
                yield (gene_id, gene_symbol, sample_id, float(value))

    long_rdd = df.rdd.flatMap(_melt_row)
    return spark.createDataFrame(long_rdd, schema=_LONG_SCHEMA)


def main() -> None:
    spark = get_spark_session("gtex_melt")
    try:
        silver_path = settings.silver_root / "gtex_expression" / "gtex_file_mode=full_per_sample"
        if not silver_path.exists():
            print(
                f"No full_per_sample silver data at {silver_path}. Set "
                "GTEX_FILE_MODE=full_per_sample in .env and re-run Phases 4-5's "
                "GTEx ingestor/promoter first -- this job has nothing to do otherwise."
            )
            return

        df = spark.read.parquet(str(silver_path))
        n_genes, n_cols = df.count(), len(df.columns)
        print(f"Wide matrix: {n_genes} genes x {n_cols} columns")

        long_df = melt_wide_to_long(df, spark)
        print(f"Long shape: {long_df.count()} rows")

        bucketed = long_df.withColumn(
            "gene_bucket", F.pmod(F.hash(F.col("ensembl_gene_id")), F.lit(_OUTPUT_BUCKETS))
        ).repartition(_OUTPUT_BUCKETS, "gene_bucket")

        output_path = settings.gold_root / "fact_expression_full"
        bucketed.write.mode("overwrite").partitionBy("gene_bucket").parquet(str(output_path))
        print(f"Wrote long fact_expression (full_per_sample) to {output_path}, "
              f"partitioned into {_OUTPUT_BUCKETS} gene buckets (not by raw gene ID -- avoids the small-files problem)")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
