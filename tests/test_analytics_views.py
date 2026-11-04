"""
Tests for Phase 11 analytics views. Uses a synthetic in-memory SQLite
database built directly (not via load_gold_into_sqlite/gold Parquet), so
these run standalone without requiring Phases 4-10 to have executed first --
same pattern as tests/test_data_quality.py.
"""

from __future__ import annotations

import sqlite3

import pandas as pd
import pytest

from analytics.views import (
    VIEW_REGISTRY,
    chromosome_variant_density,
    clinical_attribute_coverage,
    cross_study_driver_gene_comparison,
    gene_cross_fact_rollup,
    study_cohort_summary,
    survival_by_mutation_status,
    tissue_expression_profile,
    tissue_specificity_index,
)


def test_rollup_expression_not_weighted_by_other_fact_multiplicity(conn):
    # A second gene identity sharing a symbol has expression but no variants.
    # Raw cross-fact joins overweight the identity with multiple variants.
    conn.execute("INSERT INTO dim_gene SELECT 3, 'ENSG3', 'BRCA1', 2, 100, 300, 1, 'protein_coding'")
    conn.execute("INSERT INTO fact_expression VALUES (5, 3, 1, 90.0, 'median_by_tissue')")
    result = gene_cross_fact_rollup(conn).set_index('gene_symbol').loc['BRCA1']
    assert result['variant_count'] == 2
    assert result['mean_tpm_across_tissues'] == 40.0


@pytest.fixture
def conn():
    """A small, hand-built star schema in SQLite -- enough rows to
    exercise every join and aggregation, not a copy of real gold data."""
    c = sqlite3.connect(":memory:")

    pd.DataFrame({
        "chromosome_key": [1, 2], "chromosome": ["1", "17"], "reference_build": ["GRCh38"] * 2,
    }).to_sql("dim_chromosome", c, index=False)

    pd.DataFrame({
        "gene_key": [1, 2], "ensembl_gene_id": ["ENSG1", "ENSG2"],
        "gene_symbol": ["BRCA1", "TP53"], "chromosome_key": [2, 1],
        "start_position": [100, 200], "end_position": [300, 400],
        "strand": [1, -1], "gene_biotype": ["protein_coding"] * 2,
    }).to_sql("dim_gene", c, index=False)

    pd.DataFrame({
        "tissue_key": [1, 2], "tissue_name": ["Whole Blood", "Liver"],
    }).to_sql("dim_tissue", c, index=False)

    pd.DataFrame({
        "study_key": [1], "study_id": ["brca_tcga"], "cancer_type": ["Breast"],
        "source_system": ["cBioPortal"],
    }).to_sql("dim_study", c, index=False)

    pd.DataFrame({
        "subject_key": [1, 2, 3], "subject_id": ["P1", "P2", "P3"],
        "source_system": ["cBioPortal"] * 3, "sex": ["F", "M", "F"],
        "age": [45, 60, 50], "os_status": ["0:LIVING", "1:DECEASED", "0:LIVING"],
        "os_months": [24.0, 12.0, 36.0], "cancer_stage": ["II", "III", "I"],
    }).to_sql("dim_subject", c, index=False)

    pd.DataFrame({
        "variant_key": [1, 2, 3], "variation_id": ["V1", "V2", "V3"],
        "chromosome_key": [2, 2, 1], "gene_key": [1, 1, 2],
        "position_vcf": [100, 150, 250], "ref_allele_vcf": ["A"] * 3,
        "alt_allele_vcf": ["T"] * 3, "variant_type": ["SNV"] * 3,
        "clinical_significance": ["Pathogenic", "Benign", "Pathogenic"],
        "clin_sig_simple": [1, 0, 1], "review_status": ["reviewed"] * 3,
        "rsid": [None] * 3, "number_submitters": [1, 1, 1],
    }).to_sql("fact_variant", c, index=False)

    pd.DataFrame({
        "expression_key": [1, 2, 3, 4], "gene_key": [1, 1, 2, 2],
        "tissue_key": [1, 2, 1, 2], "tpm_value": [10.0, 20.0, 5.0, 5.0],
        "gtex_file_mode": ["median_by_tissue"] * 4,
    }).to_sql("fact_expression", c, index=False)

    pd.DataFrame({
        "mutation_key": [1, 2], "subject_key": [1, 2],
        "study_key": [1, 1], "gene_key": [1, 1],
        "protein_change": ["p.V1", "p.V2"], "mutation_type": ["Missense"] * 2,
    }).to_sql("fact_mutation", c, index=False)

    pd.DataFrame({
        "observation_key": [1, 2], "subject_key": [1, 2], "study_key": [1, 1],
        "clinical_attribute_id": ["SMOKING_HISTORY", "SMOKING_HISTORY"],
        "value": ["Never", "Former"],
    }).to_sql("fact_clinical_observation", c, index=False)

    yield c
    c.close()


def test_gene_cross_fact_rollup_joins_all_three_facts(conn):
    df = gene_cross_fact_rollup(conn)
    brca1 = df[df["gene_symbol"] == "BRCA1"].iloc[0]
    assert brca1["variant_count"] == 2
    assert brca1["pathogenic_variant_count"] == 1
    assert brca1["mutated_subject_count"] == 2


def test_survival_by_mutation_status_splits_correctly(conn):
    df = survival_by_mutation_status(conn)
    mutated = df[(df["gene_symbol"] == "BRCA1") & (df["mutation_status"] == "mutated")]
    assert mutated.iloc[0]["subject_count"] == 2
    assert mutated.iloc[0]["deceased_count"] == 1


def test_tissue_expression_profile_aggregates_per_tissue(conn):
    df = tissue_expression_profile(conn)
    blood = df[df["tissue_name"] == "Whole Blood"].iloc[0]
    assert blood["gene_count"] == 2
    assert blood["mean_tpm"] == 7.5


def test_study_cohort_summary_counts_subjects(conn):
    df = study_cohort_summary(conn)
    assert df.iloc[0]["study_id"] == "brca_tcga"
    assert df.iloc[0]["subject_count"] == 2
    assert df.iloc[0]["mutation_event_count"] == 2


def test_chromosome_variant_density_computes_pathogenic_pct(conn):
    df = chromosome_variant_density(conn)
    chr17 = df[df["chromosome"] == "17"].iloc[0]
    assert chr17["variant_count"] == 2
    assert chr17["pathogenic_pct"] == 50.0


def test_cross_study_driver_gene_comparison_computes_pct_of_cohort(conn):
    df = cross_study_driver_gene_comparison(conn)
    row = df[df["gene_symbol"] == "BRCA1"].iloc[0]
    assert row["mutated_subject_count"] == 2
    assert row["pct_of_study_cohort"] == 100.0


def test_clinical_attribute_coverage_counts_observations(conn):
    df = clinical_attribute_coverage(conn)
    row = df.iloc[0]
    assert row["clinical_attribute_id"] == "SMOKING_HISTORY"
    assert row["observation_count"] == 2


def test_tissue_specificity_index_flags_variable_expression(conn):
    df = tissue_specificity_index(conn)
    # BRCA1: TPM [10, 20] has real variation; TP53: TPM [5, 5] has none.
    brca1 = df[df["gene_symbol"] == "BRCA1"].iloc[0]
    tp53 = df[df["gene_symbol"] == "TP53"].iloc[0]
    assert brca1["coefficient_of_variation"] > tp53["coefficient_of_variation"]
    assert tp53["coefficient_of_variation"] == 0.0


def test_view_registry_has_all_eight_views():
    assert len(VIEW_REGISTRY) == 8
    for fn in VIEW_REGISTRY.values():
        assert callable(fn)


def test_rollup_counts_each_variant_once_for_every_audited_gene(conn):
    conn.execute('CREATE TABLE bridge_variant_gene AS SELECT variant_key,gene_key FROM fact_variant')
    conn.execute('INSERT INTO bridge_variant_gene VALUES (1,2)')
    result=gene_cross_fact_rollup(conn).set_index('gene_symbol')
    assert result.loc['BRCA1','variant_count']==2
    assert result.loc['TP53','variant_count']==2
