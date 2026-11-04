"""
Unit and integration tests for GenomeFlow MLOps & Experiment Tracking — Phase 18.

Verifies:
1. MLflow experiment run creation with parameters, metrics, tags, and serialized models.
2. Sidecar artifact logging (metadata JSON, SHAP summary).
3. Graceful degradation when MLflow tracking server is offline / unreachable.
4. ML configuration settings schema.
"""

from __future__ import annotations

import json

import mlflow
import numpy as np
import pandas as pd
import pytest

from ml.config import ml_settings
from ml.feature_engineering import create_feature_matrix
from ml.model_trainer import build_model_pipeline, log_mlflow_run, train_and_save_model


@pytest.fixture
def sample_ml_data():
    """Generates synthetic dataset for ML testing."""
    np.random.seed(42)
    n_subj = 30
    subjs = [f"SUBJ_{i:03d}" for i in range(n_subj)]
    genes = ["TP53", "BRCA1", "EGFR", "KRAS"]

    df_subj = pd.DataFrame({
        "subject_key": subjs,
        "age_at_diagnosis": np.random.uniform(45, 75, size=n_subj),
        "os_status": np.random.choice(["0:LIVING", "1:DECEASED"], size=n_subj, p=[0.6, 0.4]),
    })
    df_mut = pd.DataFrame([{"subject_key": s, "hgnc_symbol": g} for s in subjs[:10] for g in genes[:2]])
    df_expr = pd.DataFrame([{"subject_key": s, "hgnc_symbol": g, "tpm": float(np.random.gamma(2, 5))} for s in subjs for g in genes])

    return df_subj, df_mut, df_expr, genes


@pytest.mark.ml
def test_mlops_config_attributes():
    """Verify MLflow settings are properly configured in MLSettings."""
    assert hasattr(ml_settings, "mlflow_tracking_uri")
    assert hasattr(ml_settings, "mlflow_experiment_name")
    assert hasattr(ml_settings, "mlflow_enabled")
    assert isinstance(ml_settings.mlflow_experiment_name, str)
    assert len(ml_settings.mlflow_experiment_name) > 0


@pytest.mark.ml
def test_mlops_logging_local_tracking_uri(sample_ml_data, tmp_path):
    """
    Verify that log_mlflow_run records parameters, cross-validation metrics,
    model artifacts, and tags into an active MLflow run using a file-based URI.
    """
    df_subj, df_mut, df_expr, genes = sample_ml_data
    X, y, feature_names = create_feature_matrix(df_subj, df_mut, df_expr, driver_genes=genes)

    model_dir = tmp_path / "model_out"
    model_dir.mkdir(parents=True, exist_ok=True)

    pipeline, metadata = train_and_save_model(
        X=X,
        y=y,
        feature_names=feature_names,
        output_dir=model_dir,
        model_type="random_forest",
    )

    # Create dummy SHAP artifact
    shap_artifact = model_dir / "shap_summary.json"
    shap_artifact.write_text(json.dumps({"test_feature": 0.42}))

    # Use isolated local SQLite tracking URI for test (MLflow 3.x standard)
    tracking_uri = f"sqlite:///{tmp_path / 'mlflow.db'}"
    # SQLite isolates metadata only. Isolate artifacts as well so the test works
    # with a read-only checkout and never writes to the project's real mlruns.
    mlflow.tracking.MlflowClient(tracking_uri=tracking_uri).create_experiment(
        "test-genomeflow-experiment", artifact_location=(tmp_path / "artifacts").as_uri())

    run_id = log_mlflow_run(
        pipeline=pipeline,
        metadata=metadata,
        feature_names=feature_names,
        model_type="random_forest",
        tracking_uri=tracking_uri,
        experiment_name="test-genomeflow-experiment",
        run_name="test_rf_run",
        extra_artifacts=[model_dir / "_model_metadata.json", shap_artifact],
    )

    assert run_id is not None
    assert len(run_id) > 10

    # Retrieve and verify run details
    client = mlflow.tracking.MlflowClient(tracking_uri=tracking_uri)
    run = client.get_run(run_id)

    # 1. Verify Params
    assert run.data.params["model_type"] == "random_forest"
    assert int(run.data.params["n_features"]) == len(feature_names)

    # 2. Verify Metrics
    assert "mean_roc_auc" in run.data.metrics
    assert "mean_f1" in run.data.metrics
    assert 0.0 <= run.data.metrics["mean_roc_auc"] <= 1.0

    # 3. Verify Tags
    assert run.data.tags["platform"] == "GenomeFlow"
    assert run.data.tags["reference_genome"] == "GRCh38"

    # 4. Verify Artifacts & Model Loadability
    artifacts = client.list_artifacts(run_id)
    artifact_paths = [a.path for a in artifacts]
    assert "sidecars" in artifact_paths

    loaded_model = mlflow.sklearn.load_model(f"runs:/{run_id}/model")
    assert loaded_model is not None
    assert hasattr(loaded_model, "predict")


@pytest.mark.ml
def test_mlops_graceful_fallback_unreachable_server(sample_ml_data, tmp_path, monkeypatch):
    """
    Verify that when the remote MLflow tracking server is unreachable,
    log_mlflow_run logs a warning and returns None rather than raising an uncaught exception.
    """
    monkeypatch.setenv("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "1")
    monkeypatch.setenv("MLFLOW_HTTP_REQUEST_TIMEOUT", "1")

    df_subj, df_mut, df_expr, genes = sample_ml_data
    X, y, feature_names = create_feature_matrix(df_subj, df_mut, df_expr, driver_genes=genes)

    pipeline = build_model_pipeline(model_type="random_forest", random_state=42)
    pipeline.fit(X, y)

    dummy_metadata = {
        "model_name": "Test Fallback Model",
        "n_samples": len(X),
        "metrics": {"mean_roc_auc": 0.85},
        "feature_importances": {},
    }

    # Attempt logging to a non-existent port with unreachable tracking URI
    run_id = log_mlflow_run(
        pipeline=pipeline,
        metadata=dummy_metadata,
        feature_names=feature_names,
        tracking_uri="http://127.0.0.1:59999",  # unreachable endpoint
        experiment_name="test-unreachable",
    )

    # Should gracefully catch error, log warning, and return None
    assert run_id is None
