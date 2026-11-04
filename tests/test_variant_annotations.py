import pandas as pd
from api.variant_annotations import attach_annotations


def source(tmp_path, rows):
    path = tmp_path/'silver/clinvar/chromosome=1/reference_build=GRCh38'
    path.mkdir(parents=True)
    pd.DataFrame(rows).to_parquet(path/'part.parquet')
    return tmp_path/'gold'


def test_exact_source_phenotype_and_zero_frequency_are_retained(tmp_path):
    gold = source(tmp_path, [{'variation_id': '57', 'position_vcf': 12, 'ref_allele_vcf': 'A',
                            'alt_allele_vcf': 'T', 'phenotype_list': 'Condition A|not provided'}])
    variants = pd.DataFrame([{'variant_id': '57', 'chromosome': '1', 'position': 12,
                             'reference_allele': 'A', 'alternate_allele': 'T', 'allele_frequency': 0}])
    row = attach_annotations(variants, gold).iloc[0]
    assert row.phenotype_list == 'Condition A|not provided'
    assert row.phenotype_status == 'source_reported'
    assert row.phenotype_provenance['artifacts_sha256']
    assert row.allele_frequency == 0


def test_wrong_allele_does_not_borrow_phenotype(tmp_path):
    gold = source(tmp_path, [{'variation_id': '57', 'position_vcf': 12, 'ref_allele_vcf': 'A',
                            'alt_allele_vcf': 'T', 'phenotype_list': 'Condition A'}])
    result = attach_annotations(pd.DataFrame([{'variant_id': '57', 'chromosome': '1', 'position': 12,
                    'reference_allele': 'A', 'alternate_allele': 'G'}]), gold).iloc[0]
    assert result.phenotype_list is None
    assert result.phenotype_status == 'source_identity_mismatch'
    assert result.allele_frequency is None and result.allele_frequency_status == 'not_ingested'


def test_duplicate_identity_does_not_multiply_or_choose_a_source(tmp_path):
    row = {'variation_id': '57', 'position_vcf': 12, 'ref_allele_vcf': 'A', 'alt_allele_vcf': 'T', 'phenotype_list': 'A'}
    gold = source(tmp_path, [row, {**row, 'phenotype_list': 'B'}])
    result = attach_annotations(pd.DataFrame([{'variant_id': '57', 'chromosome': '1', 'position': 12,
                    'reference_allele': 'A', 'alternate_allele': 'T'}]), gold)
    assert len(result) == 1 and result.iloc[0].phenotype_list is None
