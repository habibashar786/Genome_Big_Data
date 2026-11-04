"""
Unit tests for gold_builder's dimension/fact construction logic, using small
synthetic DataFrames shaped like real silver output (not the real datasets).
"""

from __future__ import annotations

import pandas as pd

from data_transformation import gold_builder as gb


def _ensembl_silver():
    return pd.DataFrame({
        "ensembl_gene_id": ["ENSG1", "ENSG2"],
        "gene_symbol": ["TP53", "BRCA1"],
        "chromosome": ["17", "17"],
        "reference_build": ["GRCh38", "GRCh38"],
        "start_position": [100, 200],
        "end_position": [150, 250],
        "strand": [-1, -1],
        "gene_biotype": ["protein_coding", "protein_coding"],
    })


def test_build_dim_chromosome_and_dim_gene_join():
    ensembl = _ensembl_silver()
    dim_chr = gb.build_dim_chromosome(ensembl)
    dim_gene = gb.build_dim_gene(ensembl, dim_chr)

    assert len(dim_chr) == 1  # both genes on chr17
    assert len(dim_gene) == 2
    assert set(dim_gene["chromosome_key"]) == set(dim_chr["chromosome_key"])
    assert dim_gene["gene_key"].is_unique


def test_build_fact_variant_flags_unresolved_gene_symbol():
    ensembl = _ensembl_silver()
    dim_chr = gb.build_dim_chromosome(ensembl)
    dim_gene = gb.build_dim_gene(ensembl, dim_chr)

    clinvar = pd.DataFrame({
        "variation_id": ["1", "2"],
        "chromosome": ["17", "17"],
        "reference_build": ["GRCh38", "GRCh38"],
        "gene_symbol": ["TP53", "UNKNOWN_GENE"],
        "position_vcf": [123, 456],
        "ref_allele_vcf": ["A", "C"],
        "alt_allele_vcf": ["G", "T"],
        "variant_type": ["SNV", "SNV"],
        "clinical_significance": ["Pathogenic", "Benign"],
        "clin_sig_simple": [1, 0],
        "review_status": ["reviewed", "reviewed"],
        "rsid": ["rs1", "rs2"],
        "number_submitters": [3, 1],
        "phenotype_list": ["Source condition|not provided", None],
        "allele_frequency": [0, None],
    })

    fact = gb.build_fact_variant(clinvar, dim_chr, dim_gene)

    assert len(fact) == 2
    resolved = fact[fact["variation_id"] == "1"].iloc[0]
    unresolved = fact[fact["variation_id"] == "2"].iloc[0]
    assert resolved["gene_key"] == dim_gene.loc[dim_gene["gene_symbol"] == "TP53", "gene_key"].iloc[0]
    assert pd.isna(unresolved["gene_key"])
    assert resolved["phenotype_list"] == "Source condition|not provided"
    assert resolved["allele_frequency"] == 0
    assert pd.isna(unresolved["phenotype_list"])


def test_build_fact_variant_does_not_fan_out_on_duplicate_gene_symbol():
    """Regression test: dim_gene can legitimately contain multiple rows
    sharing one gene_symbol (e.g. non-coding RNA families like Y_RNA, which
    has 756 rows sharing a symbol in the real Ensembl data). Merging
    fact_variant against dim_gene directly on gene_symbol without dedup
    fans out every matching variant row -- found by running the real
    pipeline end-to-end, where it silently doubled fact_variant and
    contributed to an OOM kill during gold_builder.main()."""
    ensembl = pd.DataFrame({
        "ensembl_gene_id": ["ENSG1", "ENSG2", "ENSG3"],
        "gene_symbol": ["Y_RNA", "Y_RNA", "Y_RNA"],  # 3 distinct genes, same symbol
        "chromosome": ["17", "17", "17"],
        "reference_build": ["GRCh38"] * 3,
        "start_position": [100, 200, 300],
        "end_position": [150, 250, 350],
        "strand": [-1, -1, -1],
        "gene_biotype": ["misc_RNA"] * 3,
    })
    dim_chr = gb.build_dim_chromosome(ensembl)
    dim_gene = gb.build_dim_gene(ensembl, dim_chr)
    assert len(dim_gene) == 3  # dim_gene itself correctly keeps all 3 genes

    clinvar = pd.DataFrame({
        "variation_id": ["1"],
        "chromosome": ["17"],
        "reference_build": ["GRCh38"],
        "gene_symbol": ["Y_RNA"],
        "position_vcf": [123],
        "ref_allele_vcf": ["A"],
        "alt_allele_vcf": ["G"],
        "variant_type": ["SNV"],
        "clinical_significance": ["Pathogenic"],
        "clin_sig_simple": [1],
        "review_status": ["reviewed"],
        "rsid": ["rs1"],
        "number_submitters": [3],
    })

    fact = gb.build_fact_variant(clinvar, dim_chr, dim_gene)

    # One input variant row must produce exactly one output row, not one
    # per matching dim_gene entry.
    assert len(fact) == 1


def test_build_fact_expression_melts_wide_to_long():
    ensembl = _ensembl_silver()
    dim_chr = gb.build_dim_chromosome(ensembl)
    dim_gene = gb.build_dim_gene(ensembl, dim_chr)

    gtex = pd.DataFrame({
        "ensembl_gene_id_versioned": ["ENSG1.1", "ENSG2.1"],
        "ensembl_gene_id": ["ENSG1", "ENSG2"],
        "gene_symbol": ["TP53", "BRCA1"],
        "reference_build": ["GRCh38", "GRCh38"],
        "gtex_file_mode": ["median_by_tissue", "median_by_tissue"],
        "Whole Blood": [10.0, 5.0],
        "Liver": [2.0, 8.0],
    })
    dim_tissue = gb.build_dim_tissue(gtex)

    fact = gb.build_fact_expression(gtex, dim_gene, dim_tissue)

    assert len(fact) == 4  # 2 genes x 2 tissues
    assert set(fact["tissue_key"]) == set(dim_tissue["tissue_key"])
    assert fact["gene_key"].notna().all()


def test_build_fact_expression_skips_full_per_sample_mode():
    gtex_full = pd.DataFrame({
        "ensembl_gene_id": ["ENSG1"],
        "gene_symbol": ["TP53"],
        "gtex_file_mode": ["full_per_sample"],
        "GTEX-SAMPLE-1": [12.0],
    })
    dim_gene = pd.DataFrame({"gene_key": [1], "ensembl_gene_id": ["ENSG1"]})
    dim_tissue = pd.DataFrame({"tissue_key": [], "tissue_name": []})

    fact = gb.build_fact_expression(gtex_full, dim_gene, dim_tissue)
    assert fact.empty


def test_extract_gene_symbol_handles_flat_and_nested_shapes():
    flat = pd.DataFrame({"hugoGeneSymbol": ["TP53"]})
    assert gb._extract_gene_symbol(flat).iloc[0] == "TP53"

    nested = pd.DataFrame({"gene": [{"hugoGeneSymbol": "BRCA1"}]})
    assert gb._extract_gene_symbol(nested).iloc[0] == "BRCA1"


def test_build_dim_subject_pivots_curated_attributes():
    clinical = pd.DataFrame({
        "patientId": ["P1", "P1", "P2"],
        "clinicalAttributeId": ["AGE", "SEX", "AGE"],
        "value": ["54", "Female", "61"],
        "study_id": ["brca_tcga_pan_can_atlas_2018"] * 3,
    })

    dim_subject = gb.build_dim_subject(clinical)

    assert len(dim_subject) == 2
    p1 = dim_subject[dim_subject["subject_id"] == "P1"].iloc[0]
    assert p1["age"] == 54
    assert p1["sex"] == "Female"


def test_build_fact_clinical_observation_excludes_pivoted_attrs():
    clinical = pd.DataFrame({
        "patientId": ["P1", "P1"],
        "clinicalAttributeId": ["AGE", "SMOKING_HISTORY"],
        "value": ["54", "Never"],
        "study_id": ["brca_tcga_pan_can_atlas_2018"] * 2,
    })
    dim_subject = gb.build_dim_subject(clinical)
    dim_study = gb.build_dim_study(clinical, pd.DataFrame())

    fact = gb.build_fact_clinical_observation(clinical, dim_subject, dim_study)

    assert len(fact) == 1  # AGE was pivoted out; only SMOKING_HISTORY remains
    assert fact.iloc[0]["clinical_attribute_id"] == "SMOKING_HISTORY"
