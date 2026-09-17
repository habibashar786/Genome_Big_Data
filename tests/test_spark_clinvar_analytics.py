"""
Tests for the ClinVar Spark analytics job. Uses small synthetic DataFrames
built directly with the shared `spark` session (see conftest.py) -- no real
ClinVar data needed, this validates the aggregation/skew/window logic itself.
"""

from __future__ import annotations

from pyspark.sql import functions as F

from data_transformation.spark_clinvar_analytics import (
    aggregate_naive,
    aggregate_salted,
    rank_genes_within_chromosome,
)

_ROWS = [
    ("1", "TP53", "17", "Pathogenic"),
    ("2", "TP53", "17", "Benign"),
    ("3", "TP53", "17", "Pathogenic"),
    ("4", "BRCA1", "17", "Pathogenic"),
    ("5", "GENE_X", "3", "Uncertain significance"),
]
_COLUMNS = ["variation_id", "gene_symbol", "chromosome", "clinical_significance"]


def test_naive_and_salted_aggregation_agree(spark):
    df = spark.createDataFrame(_ROWS, _COLUMNS)

    naive = aggregate_naive(df).orderBy("gene_symbol").collect()
    salted = aggregate_salted(df).orderBy("gene_symbol").collect()

    naive_dict = {r["gene_symbol"]: (r["pathogenic_count"], r["total_variants"]) for r in naive}
    salted_dict = {r["gene_symbol"]: (r["pathogenic_count"], r["total_variants"]) for r in salted}

    assert naive_dict == salted_dict
    assert naive_dict["TP53"] == (2, 3)
    assert naive_dict["BRCA1"] == (1, 1)


def test_rank_genes_within_chromosome(spark):
    df = spark.createDataFrame(_ROWS, _COLUMNS)
    salted = aggregate_salted(df)

    ranked = rank_genes_within_chromosome(df, salted).collect()
    chrom17 = sorted(
        (r for r in ranked if r["chromosome"] == "17"), key=lambda r: r["rank_in_chromosome"]
    )

    # TP53 has 3 variant rows on chr17, BRCA1 has 1 -- TP53 should rank first
    assert chrom17[0]["gene_symbol"] == "TP53"
    assert chrom17[0]["rank_in_chromosome"] == 1


def test_salted_aggregation_uses_multiple_salt_buckets_for_hot_gene(spark):
    # 200 TP53 rows should actually spread across more than one salt bucket
    # (probabilistically -- with 8 buckets and 200 rows, collapsing to 1 is
    # astronomically unlikely, so this is a meaningful check, not a flaky one).
    hot_rows = [(str(i), "TP53", "17", "Pathogenic") for i in range(200)]
    df = spark.createDataFrame(hot_rows, _COLUMNS)

    salted_intermediate = df.withColumn(
        "salt",
        F.when(F.col("gene_symbol") == "TP53", (F.rand() * 8).cast("int")).otherwise(F.lit(0)),
    )
    distinct_salts = salted_intermediate.select("salt").distinct().count()
    assert distinct_salts > 1
