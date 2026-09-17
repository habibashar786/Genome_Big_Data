"""
Tests for the GTEx wide-to-long melt (RDD flatMap approach).
"""

from __future__ import annotations

from data_transformation.spark_gtex_melt import melt_wide_to_long


def test_melt_wide_to_long_produces_correct_row_count(spark):
    rows = [
        ("ENSG1", "TP53", "GRCh38", "median_by_tissue", 12.3, 8.1),
        ("ENSG2", "BRCA1", "GRCh38", "median_by_tissue", 3.4, 2.2),
    ]
    columns = ["ensembl_gene_id", "gene_symbol", "reference_build", "gtex_file_mode", "Whole Blood", "Liver"]
    df = spark.createDataFrame(rows, columns)

    long_df = melt_wide_to_long(df, spark)
    result = long_df.collect()

    assert len(result) == 4  # 2 genes x 2 tissues
    tp53_blood = [r for r in result if r["gene_symbol"] == "TP53" and r["sample_id"] == "Whole Blood"]
    assert len(tp53_blood) == 1
    assert tp53_blood[0]["tpm_value"] == 12.3


def test_melt_wide_to_long_raises_on_no_sample_columns(spark):
    import pytest

    df = spark.createDataFrame(
        [("ENSG1", "TP53", "GRCh38", "median_by_tissue")],
        ["ensembl_gene_id", "gene_symbol", "reference_build", "gtex_file_mode"],
    )
    with pytest.raises(ValueError, match="No sample columns found"):
        melt_wide_to_long(df, spark)
