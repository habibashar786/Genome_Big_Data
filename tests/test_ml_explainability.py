"""
Unit & Integration Tests for GenomeFlow ML Explainability (Phase 13).
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from ml.explainability import compute_shap_explanations
from ml.feature_engineering import create_feature_matrix
from ml.local_explanations import explain_local_prediction
from ml.model_trainer import train_and_save_model


@pytest.fixture
def sample_trained_model(tmp_path):
    """Fixture providing trained model artifact and feature matrix X for SHAP testing."""
    n_subj = 25
    subjs = [f"SUBJ_{i:03d}" for i in range(n_subj)]
    genes = ["TP53", "BRCA1", "EGFR", "KRAS"]

    df_subj = pd.DataFrame({
        "subject_key": subjs,
        "age_at_diagnosis": np.random.uniform(45, 75, size=n_subj),
        "os_status": np.random.choice(["0:LIVING", "1:DECEASED"], size=n_subj, p=[0.6, 0.4]),
    })
    df_mut = pd.DataFrame([{"subject_key": s, "hgnc_symbol": g} for s in subjs[:10] for g in genes[:2]])
    df_expr = pd.DataFrame([{"subject_key": s, "hgnc_symbol": g, "tpm": float(np.random.gamma(2, 5))} for s in subjs for g in genes])

    X, y, feature_names = create_feature_matrix(df_subj, df_mut, df_expr, driver_genes=genes)

    model_dir = tmp_path / "ml_models"
    _pipeline, _metadata = train_and_save_model(
        X=X,
        y=y,
        feature_names=feature_names,
        output_dir=model_dir,
        model_type="random_forest",
    )
    model_path = model_dir / "survival_classifier.joblib"
    return model_path, X, model_dir


def test_compute_shap_explanations(sample_trained_model):
    model_path, X, model_dir = sample_trained_model

    shap_meta = compute_shap_explanations(model_path=model_path, X=X, output_dir=model_dir)

    assert "global_feature_attributions" in shap_meta
    assert "sample_explanations" in shap_meta
    assert "disclaimer" in shap_meta
    assert shap_meta["n_samples"] == len(X)
    assert shap_meta["n_features"] == len(X.columns)
    assert "MUST NOT be interpreted as clinical diagnosis" in shap_meta["disclaimer"]

    # Verify JSON sidecar was written to disk
    json_path = model_dir / "shap_summary.json"
    assert json_path.exists()
    content = json.loads(json_path.read_text())
    assert content["explainability_method"] == "SHAP (SHapley Additive exPlanations)"


def test_shap_missing_model_raises():
    with pytest.raises(FileNotFoundError):
        compute_shap_explanations(model_path=Path("/invalid/path/model.joblib"))


def test_shap_failure_is_not_relabelled_as_feature_importance(sample_trained_model, monkeypatch):
    import shap
    model_path, X, model_dir = sample_trained_model
    def fail(*args, **kwargs):
        raise ValueError('injected SHAP failure')
    monkeypatch.setattr(shap, 'TreeExplainer', fail)
    with pytest.raises(RuntimeError, match='no substitute importance'):
        compute_shap_explanations(model_path=model_path, X=X, output_dir=model_dir)


def test_local_shap_and_lime_explanations_are_method_labelled(sample_trained_model):
    model_path, X, model_dir = sample_trained_model
    pipeline = joblib.load(model_path)
    background = pd.read_csv(model_dir / "explanation_background.csv")

    explanations = explain_local_prediction(pipeline, X.iloc[[0]], background, num_lime_samples=64)

    assert {item["method"] for item in explanations} == {"SHAP", "LIME"}
    for item in explanations:
        assert item["status"] in {"available", "unavailable"}
        assert item["implementation"]
        assert item["random_seed"] == 42
    assert any(item["method"] == "LIME" and item["status"] == "available" for item in explanations)
