"""
Unit & Integration Tests for GenomeFlow ML Pipeline (Phase 12).
"""

import json

import joblib
import numpy as np
import pandas as pd
import pytest

from ml.evaluate import generate_evaluation_report
from ml.feature_engineering import create_feature_matrix, load_gold_tables
from ml.model_trainer import (
    build_model_pipeline,
    build_oof_evaluation_artifact,
    evaluate_cross_validation,
    train_and_save_model,
)
from ml.run_pipeline import run_ml_pipeline


@pytest.fixture
def sample_ml_data():
    """Generates synthetic subject, mutation, and expression data for offline testing."""
    n_subj = 30
    subjs = [f"SUBJ_{i:03d}" for i in range(n_subj)]
    genes = ["TP53", "BRCA1", "EGFR", "KRAS"]

    df_subj = pd.DataFrame({
        "subject_key": subjs,
        "age_at_diagnosis": np.random.uniform(40, 80, size=n_subj),
        "os_status": np.random.choice(["0:LIVING", "1:DECEASED"], size=n_subj, p=[0.6, 0.4]),
    })

    mut_rows = []
    for s in subjs:
        if np.random.rand() > 0.5:
            g = np.random.choice(genes)
            mut_rows.append({"subject_key": s, "hgnc_symbol": g})
    df_mut = pd.DataFrame(mut_rows)

    expr_rows = []
    for s in subjs:
        for g in genes:
            expr_rows.append({"subject_key": s, "hgnc_symbol": g, "tpm": float(np.random.gamma(2, 5))})
    df_expr = pd.DataFrame(expr_rows)

    return df_subj, df_mut, df_expr, genes


def test_feature_engineering_matrix_construction(sample_ml_data):
    df_subj, df_mut, df_expr, genes = sample_ml_data
    X, y, feature_names = create_feature_matrix(df_subj, df_mut, df_expr, driver_genes=genes)

    assert len(X) == len(df_subj)
    assert len(y) == len(df_subj)
    assert set(y.unique()).issubset({0, 1})
    assert "age_at_diagnosis" in feature_names
    assert "mutation_count" in feature_names
    assert "mut_TP53" in feature_names
    assert "expr_TP53" in feature_names
    assert X.isna().sum().sum() == 0  # Imputation handles all NaNs


def test_build_model_pipeline():
    pipeline_rf = build_model_pipeline("random_forest")
    assert pipeline_rf is not None

    pipeline_lr = build_model_pipeline("logistic_regression")
    assert pipeline_lr is not None

    with pytest.raises(ValueError):
        build_model_pipeline("invalid_model_type")


def test_evaluate_cross_validation(sample_ml_data):
    df_subj, df_mut, df_expr, genes = sample_ml_data
    X, y, _ = create_feature_matrix(df_subj, df_mut, df_expr, driver_genes=genes)

    metrics = evaluate_cross_validation(X, y, model_type="random_forest", n_splits=3)
    assert "mean_roc_auc" in metrics
    assert "mean_f1" in metrics
    assert 0.0 <= metrics["mean_roc_auc"] <= 1.0
    assert 0.0 <= metrics["mean_f1"] <= 1.0


def test_oof_evaluation_artifact_has_traceable_metrics(sample_ml_data):
    df_subj, df_mut, df_expr, genes = sample_ml_data
    X, y, _ = create_feature_matrix(df_subj, df_mut, df_expr, driver_genes=genes)
    artifact = build_oof_evaluation_artifact(X, y, model_type="logistic_regression", n_splits=3)
    assert artifact["evaluation_type"] == "stratified_out_of_fold"
    assert len(artifact["oof_predictions"]) == len(y)
    assert len(artifact["roc_curve"]) >= 2
    assert "brier_score" in artifact
    assert artifact["calibration_curve"]


def test_train_and_save_model(sample_ml_data, tmp_path):
    df_subj, df_mut, df_expr, genes = sample_ml_data
    X, y, feature_names = create_feature_matrix(df_subj, df_mut, df_expr, driver_genes=genes)

    _pipeline, _metadata = train_and_save_model(
        X=X,
        y=y,
        feature_names=feature_names,
        output_dir=tmp_path,
        model_type="random_forest",
    )

    model_file = tmp_path / "survival_classifier.joblib"
    meta_file = tmp_path / "_model_metadata.json"
    evaluation_file = tmp_path / "evaluation_report.json"
    manifest_file = tmp_path / "run_manifest.json"

    assert model_file.exists()
    assert meta_file.exists()
    assert evaluation_file.exists()
    assert manifest_file.exists()

    meta_content = json.loads(meta_file.read_text())
    assert meta_content["model_type"] == "random_forest"
    assert "disclaimer" in meta_content
    assert "MUST NOT be interpreted as clinical diagnosis" in meta_content["disclaimer"]
    assert json.loads(manifest_file.read_text())["promotion_status"] == "research_only_not_promoted"


def test_run_ml_pipeline_end_to_end(tmp_path):
    gold_dir = tmp_path / "gold"
    out_dir = tmp_path / "output"

    model_path = run_ml_pipeline(gold_dir=gold_dir, output_dir=out_dir, allow_synthetic=True)
    assert model_path.exists()

    loaded_model = joblib.load(model_path)
    assert hasattr(loaded_model, "predict")


def test_missing_gold_cannot_silently_train_synthetic(tmp_path):
    with pytest.raises(ValueError, match="synthetic training requires"):
        run_ml_pipeline(gold_dir=tmp_path / "missing", output_dir=tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_gold_builder_parquet_files_are_loaded(tmp_path):
    for name in ("dim_subject", "fact_mutation", "fact_expression"):
        pd.DataFrame({"subject_key": [123]}).to_parquet(tmp_path / f"{name}.parquet")
    tables = load_gold_tables(tmp_path)
    assert all(table["subject_key"].tolist() == [123] for table in tables)


def test_evaluation_report():
    y_true = np.array([0, 1, 0, 1, 1, 0])
    y_pred = np.array([0, 1, 0, 0, 1, 0])
    y_prob = np.array([0.1, 0.8, 0.2, 0.4, 0.9, 0.3])

    report = generate_evaluation_report(y_true, y_pred, y_prob)
    assert "confusion_matrix" in report
    assert "roc_auc" in report
    assert report["roc_auc"] > 0.5
    assert report["accuracy"] > 0.0
    assert report["confusion_matrix"]["true_positives"] >= 0
    assert len(report["roc_curve"]) >= 2


def test_clinical_mutation_profile_excludes_unknown_outcomes_and_tissue_expression():
    subjects = pd.DataFrame({"subject_key": [1, 2, 3, 4], "age": [40, 70, None, 50],
                             "os_status": ["0:LIVING", "1:DECEASED", None, "unknown"]})
    mutations = pd.DataFrame({"subject_key": [1, 2], "gene_symbol": ["TP53", "KRAS"]})
    tissue_expression = pd.DataFrame({"gene_key": [1], "tissue_key": [1], "tpm_value": [99.]})
    X, y, names = create_feature_matrix(subjects, mutations, tissue_expression,
                                      driver_genes=["TP53", "KRAS"], input_profile="clinical_mutation")
    assert y.tolist() == [0, 1]
    assert X.age_at_diagnosis.tolist() == [40, 70]
    assert X.mut_TP53.tolist() == [1, 0]
    assert not any(name.startswith('expr_') for name in names)
    assert X.attrs['input_contract']['excluded_missing_or_unknown_outcome'] == 2
    with pytest.raises(ValueError, match='subject-linked expression'):
        create_feature_matrix(subjects, mutations, tissue_expression, driver_genes=["TP53"])


def test_missing_outcomes_never_generated(sample_ml_data):
    subjects, mutations, expression, genes = sample_ml_data
    with pytest.raises(ValueError, match='outcomes cannot be synthesized'):
        create_feature_matrix(subjects.drop(columns='os_status'), mutations, expression, driver_genes=genes)


def test_gene_key_join_preserves_subject_mutations(tmp_path):
    pd.DataFrame({'subject_key':[1], 'gene_key':[42]}).to_parquet(tmp_path/'fact_mutation.parquet')
    pd.DataFrame({'gene_key':[42], 'gene_symbol':['TP53']}).to_parquet(tmp_path/'dim_gene.parquet')
    _, mutations, _ = load_gold_tables(tmp_path)
    assert mutations.gene_symbol.tolist() == ['TP53']


def test_imputation_is_fit_only_inside_model_pipeline():
    pipeline = build_model_pipeline()
    X = pd.DataFrame({'age':[10., 30., np.nan], 'mut_TP53':[0., 1., 0.]})
    pipeline.fit(X, pd.Series([0, 1, 0]))
    assert pipeline.named_steps['imputer'].statistics_[0] == 20.
    assert pipeline.predict_proba(pd.DataFrame({'age':[np.nan], 'mut_TP53':[1.]})).shape == (1, 2)
