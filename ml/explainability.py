"""
GenomeFlow ML Explainability & Model Interpretability Module — Phase 13.

Calculates SHAP (SHapley Additive exPlanations) values to provide global feature
importance attributions and local sample-level explanations for genomic survival
and phenotype models.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ml.config import ml_settings

logger = logging.getLogger(__name__)


def compute_shap_explanations(
    model_path: Path | None = None,
    X: pd.DataFrame | None = None,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Computes global and sample-level SHAP feature attributions for a trained model pipeline.

    Returns structured explainability metadata containing:
      - `global_feature_attributions`: mean absolute SHAP values per feature, sorted descending
      - `sample_explanations`: top positive/negative feature contributions for first N samples
      - `disclaimer`: non-causation framing disclaimer
    """
    target_model_path = model_path or (ml_settings.model_output_dir / "survival_classifier.joblib")
    target_output_dir = output_dir or ml_settings.model_output_dir
    target_output_dir.mkdir(parents=True, exist_ok=True)

    if not target_model_path.exists():
        raise FileNotFoundError(f"Trained model not found at '{target_model_path}'. Train model first.")

    pipeline = joblib.load(target_model_path)
    clf = pipeline.named_steps["classifier"]

    # Read feature names from metadata sidecar if available
    meta_path = target_model_path.parent / "_model_metadata.json"
    feature_names = list(X.columns) if X is not None else []
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        feature_names = meta.get("feature_names", feature_names)

    # Use the persisted training background when input is omitted.
    if X is None or X.empty:
        background_path = target_model_path.parent / "explanation_background.csv"
        if not background_path.exists():
            raise ValueError("SHAP requires observed input or the stored training background.")
        X = pd.read_csv(background_path).reindex(columns=feature_names)

    # Scale input features using pipeline scaler
    X_scaled = pipeline[:-1].transform(X)

    # Compute SHAP values using TreeExplainer or generic Explainer
    try:
        import shap
        explainer = shap.TreeExplainer(clf)
        shap_values = explainer.shap_values(X_scaled)
    except Exception as err:
        raise RuntimeError("Global SHAP failed; no substitute importance method was labelled SHAP.") from err

    # Handle multi-class / binary array output structures from SHAP
    if isinstance(shap_values, list):
        # Select positive class index (1) if list
        shap_array = np.array(shap_values[1] if len(shap_values) > 1 else shap_values[0])
    elif len(np.shape(shap_values)) == 3:
        # Array of shape (n_samples, n_features, n_classes)
        shap_array = shap_values[:, :, 1]
    else:
        shap_array = np.array(shap_values)

    # Global feature attribution: mean absolute SHAP value per feature
    mean_abs_shap = np.mean(np.abs(shap_array), axis=0)
    global_attributions = dict(
        sorted(
            zip(feature_names, [float(v) for v in mean_abs_shap]),
            key=lambda item: item[1],
            reverse=True,
        )
    )

    # Local sample-level explanations (top 3 features for first 5 samples)
    sample_explanations = []
    for i in range(min(5, len(X))):
        sample_shap = dict(zip(feature_names, [float(v) for v in shap_array[i]]))
        sorted_sample = sorted(sample_shap.items(), key=lambda item: abs(item[1]), reverse=True)[:3]
        sample_explanations.append({
            "sample_index": i,
            "top_contributing_features": [
                {"feature": feat, "shap_val": round(val, 4)} for feat, val in sorted_sample
            ]
        })

    result_payload: dict[str, Any] = {
        "explainability_method": "SHAP (SHapley Additive exPlanations)",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "n_samples": len(X),
        "n_features": len(feature_names),
        "global_feature_attributions": global_attributions,
        "sample_explanations": sample_explanations,
        "disclaimer": ml_settings.disclaimer,
    }

    # Save metadata JSON sidecar
    output_json_path = target_output_dir / "shap_summary.json"
    output_json_path.write_text(json.dumps(result_payload, indent=2))
    logger.info("Saved SHAP explainability summary to %s", output_json_path)

    return result_payload
