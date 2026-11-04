"""
GenomeFlow ML Evaluation Module — Phase 12.

Provides model evaluation functions, metrics reports, feature importance summaries,
and inference test utilities.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

logger = logging.getLogger(__name__)


def generate_evaluation_report(
    y_true: pd.Series | np.ndarray,
    y_pred: pd.Series | np.ndarray,
    y_prob: pd.Series | np.ndarray | None = None,
) -> dict[str, Any]:
    """
    Generates a structured evaluation report dictionary given ground truth and predictions.
    """
    y_true_array = np.asarray(y_true)
    y_pred_array = np.asarray(y_pred)
    cm = confusion_matrix(y_true_array, y_pred_array, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel() if cm.size == 4 else (0, 0, 0, 0)

    report_dict = classification_report(y_true_array, y_pred_array, output_dict=True, zero_division=0)

    has_both_classes = len(np.unique(y_true_array)) > 1
    auc = float(roc_auc_score(y_true_array, y_prob)) if y_prob is not None and has_both_classes else None
    roc_points: list[dict[str, float]] = []
    if y_prob is not None and has_both_classes:
        false_positive_rate, true_positive_rate, thresholds = roc_curve(y_true_array, y_prob)
        roc_points = [
            {
                "false_positive_rate": float(fpr),
                "true_positive_rate": float(tpr),
                "threshold": float(threshold),
            }
            for fpr, tpr, threshold in zip(false_positive_rate, true_positive_rate, thresholds)
        ]

    results = {
        "artifact_schema_version": "1.0",
        "threshold": 0.5,
        "confusion_matrix": {
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "true_positives": int(tp),
        },
        "roc_auc": auc,
        "accuracy": float(accuracy_score(y_true_array, y_pred_array)),
        "precision": float(precision_score(y_true_array, y_pred_array, zero_division=0)),
        "recall": float(recall_score(y_true_array, y_pred_array, zero_division=0)),
        "f1": float(f1_score(y_true_array, y_pred_array, zero_division=0)),
        "roc_curve": roc_points,
        "classification_report": report_dict,
    }
    return results


def print_feature_importance_summary(feature_importances: dict[str, float], top_n: int = 10) -> None:
    """
    Logs top N most important features sorted descending.
    """
    sorted_features = sorted(feature_importances.items(), key=lambda x: x[1], reverse=True)[:top_n]
    logger.info("Top %d Feature Importances:", top_n)
    for feat, imp in sorted_features:
        logger.info("  %-25s: %.4f", feat, imp)
