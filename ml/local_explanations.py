"""Artifact-aware local SHAP and LIME explanations for one model prediction."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _positive_class_shap_values(values: Any) -> np.ndarray:
    """Normalizes SHAP's version-dependent binary-class output to one vector."""
    if isinstance(values, list):
        return np.asarray(values[1] if len(values) > 1 else values[0])[0]
    array = np.asarray(values)
    if array.ndim == 3:
        return array[0, :, 1]
    return array[0]


def _contributions(feature_names: list[str], values: np.ndarray, limit: int = 8) -> list[dict[str, float | str]]:
    ranked = sorted(zip(feature_names, values.tolist()), key=lambda item: abs(item[1]), reverse=True)[:limit]
    return [{"feature": name, "value": round(float(value), 6)} for name, value in ranked]


def explain_local_prediction(
    pipeline: Any,
    row: pd.DataFrame,
    background: pd.DataFrame | None,
    *,
    random_seed: int = 42,
    num_lime_samples: int = 512,
) -> list[dict[str, Any]]:
    """Returns method-labelled local explanations without silently substituting a fallback.

    A failed method is reported as ``unavailable``. It is never relabelled as
    SHAP or LIME, preventing an approximate importance score from being shown
    as a faithful local explanation.
    """
    feature_names = list(row.columns)
    classifier = pipeline.named_steps["classifier"]
    scaled_row = pipeline[:-1].transform(row)
    explanations: list[dict[str, Any]] = []

    try:
        import shap

        shap_values = shap.TreeExplainer(classifier).shap_values(scaled_row)
        explanations.append({
            "method": "SHAP",
            "status": "available",
            "implementation": "shap.TreeExplainer",
            "target_class": "positive_class",
            "random_seed": random_seed,
            "contributions": _contributions(feature_names, _positive_class_shap_values(shap_values)),
            "limitations": "Explains this fitted model's local behavior only; it does not establish biological causality or clinical validity.",
        })
    except Exception as err:  # noqa: BLE001
        explanations.append({
            "method": "SHAP",
            "status": "unavailable",
            "implementation": "shap.TreeExplainer",
            "target_class": "positive_class",
            "random_seed": random_seed,
            "contributions": [],
            "limitations": f"SHAP was not generated for this request: {type(err).__name__}.",
        })

    if background is None or background.empty:
        explanations.append({
            "method": "LIME",
            "status": "unavailable",
            "implementation": "lime.lime_tabular.LimeTabularExplainer",
            "target_class": "positive_class",
            "random_seed": random_seed,
            "contributions": [],
            "limitations": "The training-background artifact required for LIME is unavailable for this model run.",
        })
        return explanations

    try:
        from lime.lime_tabular import LimeTabularExplainer

        aligned_background = background.reindex(columns=feature_names)
        local_row = row.iloc[0].to_numpy(dtype=float)
        if "imputer" in pipeline.named_steps:
            imputer = pipeline.named_steps["imputer"]
            aligned_background = pd.DataFrame(imputer.transform(aligned_background), columns=feature_names)
            local_row = imputer.transform(row)[0]
        else:
            aligned_background = aligned_background.fillna(0.0)
        explainer = LimeTabularExplainer(
            training_data=aligned_background.to_numpy(dtype=float),
            feature_names=feature_names,
            class_names=["negative_class", "positive_class"],
            mode="classification",
            discretize_continuous=False,
            random_state=random_seed,
        )

        def predict_proba_with_columns(candidates: np.ndarray) -> np.ndarray:
            return pipeline.predict_proba(pd.DataFrame(candidates, columns=feature_names))

        local = explainer.explain_instance(
            local_row,
            predict_proba_with_columns,
            labels=(1,),
            num_features=min(8, len(feature_names)),
            num_samples=num_lime_samples,
        )
        weights = np.zeros(len(feature_names), dtype=float)
        for feature_index, weight in local.as_map().get(1, []):
            weights[int(feature_index)] = float(weight)
        explanations.append({
            "method": "LIME",
            "status": "available",
            "implementation": "lime.lime_tabular.LimeTabularExplainer",
            "target_class": "positive_class",
            "random_seed": random_seed,
            "contributions": _contributions(feature_names, weights),
            "limitations": "A deterministic local surrogate over the stored training background; it does not establish biological causality or clinical validity.",
        })
    except Exception as err:  # noqa: BLE001
        explanations.append({
            "method": "LIME",
            "status": "unavailable",
            "implementation": "lime.lime_tabular.LimeTabularExplainer",
            "target_class": "positive_class",
            "random_seed": random_seed,
            "contributions": [],
            "limitations": f"LIME was not generated for this request: {type(err).__name__}.",
        })

    return explanations
