"""
Tests for source-specific transform() overrides -- the actual "conforming"
logic in Phase 5 (numeric coercion, dropping out-of-scope rows).
"""

from __future__ import annotations

import pandas as pd

from data_transformation.silver_promoters import (
    ClinVarSilverPromoter,
    EnsemblSilverPromoter,
)


def test_ensembl_transform_coerces_and_drops_bad_coordinates():
    df = pd.DataFrame({
        "ensembl_gene_id": ["ENSG1", "ENSG2"],
        "start_position": ["100", "not_a_number"],
        "end_position": ["200", "300"],
    })

    result = EnsemblSilverPromoter().transform(df)

    assert len(result) == 1
    assert result.iloc[0]["ensembl_gene_id"] == "ENSG1"
    assert result.iloc[0]["start_position"] == 100


def test_clinvar_transform_drops_rows_without_vcf_coordinates():
    df = pd.DataFrame({
        "variation_id": ["1", "2"],
        "position_vcf": ["7676154", None],
        "ref_allele_vcf": ["C", "A"],
        "alt_allele_vcf": ["T", None],  # row 2 missing alt allele -> out of scope, dropped
    })

    result = ClinVarSilverPromoter().transform(df)

    assert len(result) == 1
    assert result.iloc[0]["variation_id"] == "1"
    assert result.iloc[0]["position_vcf"] == 7676154
