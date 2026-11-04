import pandas as pd
import pytest

from data_ingestion.patient_expression import UNIT, build_subject_expression
from data_transformation.gold_builder import build_dim_subject
from ml.feature_engineering import create_feature_matrix


def test_subject_identity_is_scoped_to_study():
    clinical = pd.DataFrame({"study_id": ["A", "B"], "patientId": ["P1", "P1"],
        "clinicalAttributeId": ["AGE", "AGE"], "value": ["40", "70"]})
    subjects = build_dim_subject(clinical)
    assert len(subjects) == 2
    assert subjects.set_index('study_id').age.to_dict() == {"A": 40, "B": 70}


def expression_rows():
    return pd.DataFrame({"study_id": ["A", "A", "B"], "patientId": ["P1"]*3,
        "sampleId": ["S2", "S1", "S3"], "sampleType": ["Primary Solid Tumor"]*3,
        "sequenced": [True]*3,
        "gene_symbol": ["TP53"]*3, "expression_value": [20., 10., 90.],
        "expression_unit": [UNIT]*3, "molecularProfileId": ["profile"]*3})


def test_primary_sample_selection_and_patient_join_never_cross_studies():
    subjects = pd.DataFrame({"study_id": ["A", "B"], "subject_id": ["P1", "P1"], "subject_key": [1, 2]})
    result, report = build_subject_expression(expression_rows(), subjects)
    assert result.set_index('subject_key').expression_value.to_dict() == {1:10., 2:90.}
    assert report['selected_rows'] == 2


def test_duplicate_observations_and_mixed_units_rejected():
    raw = expression_rows()
    subjects = pd.DataFrame({"study_id": ["A"], "subject_id": ["P1"], "subject_key": [1]})
    with pytest.raises(ValueError, match='Duplicate'):
        build_subject_expression(pd.concat([raw, raw.iloc[:1]]), subjects)
    raw.loc[0, 'expression_unit'] = 'TPM'
    with pytest.raises(ValueError, match='single declared RSEM'):
        build_subject_expression(raw, subjects)


def test_unsequenced_rna_samples_are_excluded_from_multiomic_cohort():
    raw = expression_rows()
    raw.loc[raw.study_id.eq('A'), 'sequenced'] = False
    subjects = pd.DataFrame({"study_id": ["A", "B"], "subject_id": ["P1", "P1"], "subject_key": [1, 2]})
    selected, report = build_subject_expression(raw, subjects)
    assert selected.subject_key.tolist() == [2]
    assert report['excluded_non_primary_or_unsequenced_rows'] == 2


def test_rsem_features_preserve_units_and_exclude_unprofiled_patients():
    subjects = pd.DataFrame({'subject_key':[1,2,3], 'age':[40,50,60],
                             'os_status':['0:LIVING','1:DECEASED','0:LIVING']})
    expression = pd.DataFrame({'subject_key':[1,2], 'gene_symbol':['TP53']*2,
        'expression_value':[100., 250.], 'expression_unit':[UNIT]*2})
    X, y, names = create_feature_matrix(subjects, pd.DataFrame(), expression,
        driver_genes=['TP53'], input_profile='multiomic')
    assert X.expr_rsem_TP53.tolist() == [100.,250.]
    assert y.tolist() == [0,1]
    assert 'expr_TP53' not in names
    assert X.attrs['input_contract']['excluded_missing_patient_expression'] == 1
