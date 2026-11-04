"""
Shared FastAPI Dependencies & Data Loaders — Phase 14.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import joblib
import pandas as pd

from api.config import api_settings

logger = logging.getLogger(__name__)

# Model cache in memory
_CACHED_MODEL_PIPELINE: Any = None
_CACHED_MODEL_METADATA: dict[str, Any] | None = None


def get_analytics_view_df(view_name: str) -> pd.DataFrame:
    """
    Loads Parquet data for an analytics view. Returns empty DataFrame if not found.
    """
    view_path = api_settings.analytics_root / f"{view_name}.parquet"
    if view_path.exists():
        return pd.read_parquet(view_path)
    return pd.DataFrame()


def get_trained_model() -> tuple[Any, dict[str, Any]]:
    """
    Loads and caches trained ML pipeline and model metadata from data lake gold layer.
    """
    global _CACHED_MODEL_PIPELINE, _CACHED_MODEL_METADATA

    if _CACHED_MODEL_PIPELINE is not None and _CACHED_MODEL_METADATA is not None:
        return _CACHED_MODEL_PIPELINE, _CACHED_MODEL_METADATA

    model_path = api_settings.model_dir / "survival_classifier.joblib"
    meta_path = api_settings.model_dir / "_model_metadata.json"

    if model_path.exists():
        _CACHED_MODEL_PIPELINE = joblib.load(model_path)
        if meta_path.exists():
            _CACHED_MODEL_METADATA = json.loads(meta_path.read_text())
        else:
            _CACHED_MODEL_METADATA = {"feature_names": []}
        return _CACHED_MODEL_PIPELINE, _CACHED_MODEL_METADATA

    # Fallback to in-memory fitted pipeline if model file is absent during test execution
    from ml.run_pipeline import run_ml_pipeline
    model_path = run_ml_pipeline(output_dir=api_settings.model_dir)
    _CACHED_MODEL_PIPELINE = joblib.load(model_path)
    if meta_path.exists():
        _CACHED_MODEL_METADATA = json.loads(meta_path.read_text())
    else:
        _CACHED_MODEL_METADATA = {"feature_names": []}
    return _CACHED_MODEL_PIPELINE, _CACHED_MODEL_METADATA


def get_evaluation_artifact() -> dict[str, Any] | None:
    """Returns the persisted OOF evaluation artifact, if the current model run has one."""
    artifact_path = api_settings.model_dir / "evaluation_report.json"
    if not artifact_path.exists():
        return None
    return json.loads(artifact_path.read_text())


def get_explanation_background(metadata: dict[str, Any]) -> pd.DataFrame | None:
    """Loads the model-run background data used for deterministic LIME explanations."""
    filename = metadata.get("explanation_background_artifact")
    if not filename:
        return None
    artifact_path = api_settings.model_dir / filename
    if not artifact_path.exists():
        return None
    return pd.read_csv(artifact_path)
