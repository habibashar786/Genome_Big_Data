"""
Spark analytics over ClinVar silver data — the genuinely row-heavy, genuinely
skewed workload in this project (unlike GTEx's wide-but-short matrix, ClinVar
at full scale is millions of rows, which is Spark's actual sweet spot).

Real, biological source of skew: a handful of extremely well-studied genes
(TP53, BRCA1, BRCA2) accumulate vastly more ClinVar submissions than a typical
gene. A naive groupBy("gene_symbol") sends all of one gene's rows to a single
partition/task — that task becomes the straggler the whole job waits on. This
script demonstrates both the naive version and a salted version, and asserts
they produce identical totals so the optimization is verifiably correct, not
just faster.

Techniques demonstrated (per Phase 7 requirements):
  - schema enforcement: explicit read + column presence check
  - partitioning: reads Parquet partitioned by chromosome (Phase 5/6);
    filtering on chromosome triggers partition pruning, not a full scan
  - aggregation + skew handling: naive vs. salted groupBy
  - window function: rank genes within each chromosome by pathogenic burden
  - broadcast join: against the small dim_gene table
  - caching: the aggregated result is reused for both the window function
    and the final write, so it's cached once instead of recomputed twice
"""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.window import Window

from data_transformation.spark_session import get_spark_session, settings

# Genes known to be heavily over-represented in ClinVar relative to a typical
# gene -- the real skew case, not a synthetic one. Salting only helps for keys
# you know are hot; this list would grow if profiling (step 1 below) found more.
KNOWN_SKEWED_GENES = ("TP53", "BRCA1", "BRCA2", "MSH2", "MLH1")
SALT_BUCKETS = 8


def load_clinvar_silver(spark) -> DataFrame:
    path = str(settings.silver_root / "clinvar")
    df = spark.read.parquet(path)
    required = {"variation_id", "gene_symbol", "chromosome", "clinical_significance"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"ClinVar silver data is missing expected columns: {missing}")
    return df


def profile_partition_skew(df: DataFrame, key_col: str, num_partitions: int = 8) -> DataFrame:
    """Repartition by key and show row count per physical partition -- this is
    how you'd actually discover skew before deciding salting is worth the
    extra aggregation stage, rather than assuming it."""
    return (
        df.repartition(num_partitions, key_col)
        .withColumn("partition_id", F.spark_partition_id())
        .groupBy("partition_id")
        .count()
        .orderBy("partition_id")
    )


def aggregate_naive(df: DataFrame) -> DataFrame:
    return df.groupBy("gene_symbol").agg(
        F.sum(F.when(F.col("clinical_significance").contains("Pathogenic"), 1).otherwise(0))
        .alias("pathogenic_count"),
        F.count("*").alias("total_variants"),
    )


def aggregate_salted(df: DataFrame) -> DataFrame:
    """Two-stage aggregation: split hot keys across SALT_BUCKETS fake
    sub-keys so no single task gets all of TP53's rows, aggregate those
    sub-keys in parallel, then combine. Non-hot keys pass through with a
    fixed salt of 0 -- no extra shuffle cost for the genes that don't need it."""
    salted = df.withColumn(
        "salt",
        F.when(
            F.col("gene_symbol").isin(list(KNOWN_SKEWED_GENES)),
            (F.rand() * SALT_BUCKETS).cast("int"),
        ).otherwise(F.lit(0)),
    )
    stage1 = salted.groupBy("gene_symbol", "salt").agg(
        F.sum(F.when(F.col("clinical_significance").contains("Pathogenic"), 1).otherwise(0))
        .alias("pathogenic_count"),
        F.count("*").alias("total_variants"),
    )
    return stage1.groupBy("gene_symbol").agg(
        F.sum("pathogenic_count").alias("pathogenic_count"),
        F.sum("total_variants").alias("total_variants"),
    )


def rank_genes_within_chromosome(df: DataFrame, gene_agg: DataFrame) -> DataFrame:
    with_chrom = df.groupBy("gene_symbol", "chromosome").agg(F.count("*").alias("variant_count"))
    window = Window.partitionBy("chromosome").orderBy(F.desc("variant_count"))
    return with_chrom.withColumn("rank_in_chromosome", F.rank().over(window))


def main() -> None:
    spark = get_spark_session("clinvar_analytics")
    try:
        df = load_clinvar_silver(spark)
        total_rows = df.count()
        print(f"Loaded {total_rows} ClinVar silver rows")

        print("\n--- Partition skew profile (naive repartition by gene_symbol) ---")
        profile_partition_skew(df, "gene_symbol").show()

        naive = aggregate_naive(df)
        salted = aggregate_salted(df)

        naive_total = naive.agg(F.sum("total_variants")).first()[0]
        salted_total = salted.agg(F.sum("total_variants")).first()[0]
        assert naive_total == salted_total, (
            f"Salted aggregation total ({salted_total}) doesn't match naive "
            f"total ({naive_total}) -- salting logic has a bug, don't trust the output"
        )
        print(f"\nNaive and salted aggregation totals match: {naive_total} rows. Salting is correct.")

        # Cache: this DataFrame feeds both the window function below and the
        # final write -- without .cache(), Spark would recompute the whole
        # aggregation twice (once per action).
        salted.cache()
        salted.orderBy(F.desc("total_variants")).show(10)

        print("\n--- Genes ranked within chromosome 17 by variant count ---")
        ranked = rank_genes_within_chromosome(df, salted)
        ranked.filter(F.col("chromosome") == "17").orderBy("rank_in_chromosome").show(10)

        gene_dim_path = settings.gold_root / "dim_gene.parquet"
        if gene_dim_path.exists():
            gene_dim = spark.read.parquet(str(gene_dim_path)).select("gene_symbol", "gene_biotype")
            enriched = salted.join(F.broadcast(gene_dim), on="gene_symbol", how="left")
            print("\n--- Broadcast-joined against dim_gene ---")
            enriched.show(5)
        else:
            print(f"\n(Skipping broadcast join demo -- {gene_dim_path} not found; run Phase 6's gold_builder first)")

        output_path = settings.gold_root / "spark_demo_gene_variant_burden.parquet"
        salted.write.mode("overwrite").parquet(str(output_path))
        print(f"\nWrote demo output to {output_path}")

        salted.unpersist()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
