"""
GenomeFlow ML Model Trainer Module — Phase 12.

Trains, evaluates via Stratified K-Fold cross-validation, and serializes machine
learning models for genomic survival and phenotype prediction.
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
from sklearn.calibration import calibration_curve
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ml.config import ml_settings
from ml.evaluate import generate_evaluation_report
from ml.reproducibility import write_run_manifest

logger = logging.getLogger(__name__)


def build_model_pipeline(
    model_type: str = "random_forest",
    n_estimators: int = 100,
    max_depth: int | None = 6,
    random_state: int = 42,
) -> Pipeline:
    """
    Constructs an scikit-learn Pipeline with feature scaling and classifier model.
    """
    if model_type == "random_forest":
        clf = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=random_state,
            class_weight="balanced",
        )
    elif model_type == "hist_gradient_boosting":
        clf = HistGradientBoostingClassifier(
            max_depth=max_depth,
            random_state=random_state,
            class_weight="balanced",
        )
    elif model_type == "logistic_regression":
        clf = LogisticRegression(
            max_iter=1000,
            random_state=random_state,
            class_weight="balanced",
        )
    else:
        raise ValueError(f"Unsupported model_type: '{model_type}'. Choose from 'random_forest', 'hist_gradient_boosting', 'logistic_regression'.")

    pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
        ("scaler", StandardScaler()),
        ("classifier", clf),
    ])
    return pipeline


def evaluate_cross_validation(
    X: pd.DataFrame,
    y: pd.Series,
    model_type: str = "random_forest",
    n_splits: int = 5,
    random_state: int = 42,
) -> dict[str, float]:
    """
    Performs Stratified K-Fold Cross Validation and computes mean metrics across folds.
    """
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)

    auc_scores = []
    f1_scores = []
    accuracy_scores = []
    precision_scores = []
    recall_scores = []

    for fold, (train_idx, val_idx) in enumerate(skf.split(X, y), 1):
        X_train, X_val = X.iloc[train_idx], X.iloc[val_idx]
        y_train, y_val = y.iloc[train_idx], y.iloc[val_idx]

        pipeline = build_model_pipeline(model_type=model_type, random_state=random_state + fold)
        pipeline.fit(X_train, y_train)

        # Probabilities for ROC-AUC
        if hasattr(pipeline, "predict_proba"):
            y_probs = pipeline.predict_proba(X_val)[:, 1]
            auc = float(roc_auc_score(y_val, y_probs)) if len(np.unique(y_val)) > 1 else 0.5
        else:
            auc = 0.5

        y_preds = pipeline.predict(X_val)

        auc_scores.append(auc)
        f1_scores.append(float(f1_score(y_val, y_preds, zero_division=0)))
        accuracy_scores.append(float(accuracy_score(y_val, y_preds)))
        precision_scores.append(float(precision_score(y_val, y_preds, zero_division=0)))
        recall_scores.append(float(recall_score(y_val, y_preds, zero_division=0)))

    metrics = {
        "mean_roc_auc": float(np.mean(auc_scores)),
        "std_roc_auc": float(np.std(auc_scores)),
        "mean_f1": float(np.mean(f1_scores)),
        "mean_accuracy": float(np.mean(accuracy_scores)),
        "mean_precision": float(np.mean(precision_scores)),
        "mean_recall": float(np.mean(recall_scores)),
        "cv_folds": n_splits,
    }
    logger.info("Cross-validation completed (%d folds): mean_roc_auc=%.4f, mean_f1=%.4f", n_splits, metrics["mean_roc_auc"], metrics["mean_f1"])
    return metrics


def build_oof_evaluation_artifact(
    X: pd.DataFrame,
    y: pd.Series,
    model_type: str = "random_forest",
    n_splits: int = 5,
    random_state: int = 42,
) -> dict[str, Any]:
    """Builds a persisted, out-of-fold evaluation artifact for one model/run."""
    splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    probabilities = np.zeros(len(y), dtype=float)
    predictions = np.zeros(len(y), dtype=int)
    fold_assignments = np.zeros(len(y), dtype=int)

    for fold, (train_idx, val_idx) in enumerate(splitter.split(X, y), 1):
        pipeline = build_model_pipeline(model_type=model_type, random_state=random_state + fold)
        pipeline.fit(X.iloc[train_idx], y.iloc[train_idx])
        probabilities[val_idx] = pipeline.predict_proba(X.iloc[val_idx])[:, 1]
        predictions[val_idx] = pipeline.predict(X.iloc[val_idx])
        fold_assignments[val_idx] = fold

    report = generate_evaluation_report(y, predictions, probabilities)
    precision, recall, thresholds = precision_recall_curve(y, probabilities)
    report.update({
        "evaluation_type": "stratified_out_of_fold",
        "model_type": model_type,
        "cv_folds": n_splits,
        "random_seed": random_state,
        "n_samples": len(y),
        "positive_class_prevalence": float(np.mean(y)),
        "brier_score": float(brier_score_loss(y, probabilities)),
        "calibration_curve": [
            {"mean_predicted_probability": float(predicted), "observed_frequency": float(observed)}
            for observed, predicted in zip(*calibration_curve(y, probabilities, n_bins=5, strategy="quantile"))
        ],
        "precision_recall_curve": [
            {"precision": float(p), "recall": float(r), "threshold": float(thresholds[i]) if i < len(thresholds) else None}
            for i, (p, r) in enumerate(zip(precision, recall))
        ],
        "oof_predictions": [
            {"row_index": int(i), "fold": int(fold_assignments[i]), "actual": int(y.iloc[i]), "predicted": int(predictions[i]), "probability": float(probabilities[i])}
            for i in range(len(y))
        ],
        "claim_level": "exploratory_research_only",
        "disclaimer": ml_settings.disclaimer,
    })
    return report


def compare_candidate_models(
    X: pd.DataFrame,
    y: pd.Series,
    selected_model_type: str,
    selected_artifact: dict[str, Any],
    n_splits: int,
    random_state: int,
) -> list[dict[str, Any]]:
    """Compares baseline candidates under the same OOF split protocol."""
    candidates: list[dict[str, Any]] = []
    for model_type in dict.fromkeys([selected_model_type, "logistic_regression"]):
        artifact = selected_artifact if model_type == selected_model_type else build_oof_evaluation_artifact(
            X, y, model_type=model_type, n_splits=n_splits, random_state=random_state
        )
        candidates.append({
            "model_type": model_type,
            "selected_for_inference": model_type == selected_model_type,
            "roc_auc": artifact["roc_auc"],
            "accuracy": artifact["accuracy"],
            "precision": artifact["precision"],
            "recall": artifact["recall"],
            "f1": artifact["f1"],
            "brier_score": artifact["brier_score"],
        })
    return candidates


def train_and_save_model(
    X: pd.DataFrame,
    y: pd.Series,
    feature_names: list[str],
    output_dir: Path | None = None,
    model_type: str = "random_forest",
) -> tuple[Pipeline, dict[str, Any]]:
    """
    Trains final pipeline on full dataset, computes feature importances, and saves artifacts.
    """
    target_dir = output_dir or ml_settings.model_output_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    # Cross validation evaluation metrics and traceable out-of-fold artifact.
    cv_metrics = evaluate_cross_validation(X, y, model_type=model_type, n_splits=ml_settings.cv_folds)
    evaluation_artifact = build_oof_evaluation_artifact(
        X, y, model_type=model_type, n_splits=ml_settings.cv_folds, random_state=ml_settings.random_seed
    )
    evaluation_artifact["candidate_comparison"] = compare_candidate_models(
        X, y, model_type, evaluation_artifact, ml_settings.cv_folds, ml_settings.random_seed
    )

    # Train final model on complete dataset
    pipeline = build_model_pipeline(model_type=model_type, random_state=ml_settings.random_seed)
    pipeline.fit(X, y)

    # Extract feature importances if available
    clf = pipeline.named_steps["classifier"]
    feature_importances: dict[str, float] = {}
    if hasattr(clf, "feature_importances_"):
        importances = clf.feature_importances_
        feature_importances = dict(zip(feature_names, [float(x) for x in importances]))

    metadata: dict[str, Any] = {
        "model_name": "GenomeFlow Survival Outcome Classifier",
        "model_type": model_type,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "n_samples": len(X),
        "n_features": len(feature_names),
        "feature_names": feature_names,
        "input_contract": X.attrs.get("input_contract", {}),
        "metrics": cv_metrics,
        "evaluation_artifact": "evaluation_report.json",
        "run_manifest": "run_manifest.json",
        "explanation_background_artifact": "explanation_background.csv",
        "explanation_methods": {
            "shap": "shap.TreeExplainer",
            "lime": "lime.lime_tabular.LimeTabularExplainer",
            "random_seed": ml_settings.random_seed,
        },
        "feature_importances": feature_importances,
        "disclaimer": ml_settings.disclaimer,
    }

    # Save serialized model artifact
    model_path = target_dir / "survival_classifier.joblib"
    joblib.dump(pipeline, model_path)

    # Save metadata JSON sidecar
    metadata_path = target_dir / "_model_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2))
    X.to_csv(target_dir / "explanation_background.csv", index=False)
    evaluation_path = target_dir / "evaluation_report.json"
    evaluation_path.write_text(json.dumps(evaluation_artifact, indent=2))
    write_run_manifest(target_dir, metadata, evaluation_artifact)

    logger.info("Saved trained ML model artifact to %s and metadata to %s", model_path, metadata_path)
    return pipeline, metadata


def log_mlflow_run(
    pipeline: Pipeline,
    metadata: dict[str, Any],
    feature_names: list[str],
    model_type: str = "random_forest",
    tracking_uri: str | None = None,
    experiment_name: str | None = None,
    run_name: str | None = None,
    extra_artifacts: list[Path] | None = None,
) -> str | None:
    """
    Logs hyperparameters, cross-validation metrics, model artifact, and sidecars to MLflow.
    Gracefully handles connection timeouts / unreachable tracking servers.
    """
    try:
        import mlflow
        import mlflow.sklearn
    except ImportError:
        logger.warning("MLflow is not installed. Skipping MLflow experiment logging.")
        return None

    uri = tracking_uri or ml_settings.mlflow_tracking_uri
    exp_name = experiment_name or ml_settings.mlflow_experiment_name

    try:
        mlflow.set_tracking_uri(uri)
        mlflow.set_experiment(exp_name)

        run_title = run_name or f"{model_type}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        with mlflow.start_run(run_name=run_title) as run:
            # 1. Log Hyperparameters
            clf = pipeline.named_steps.get("classifier")
            params = {
                "model_type": model_type,
                "n_samples": metadata.get("n_samples", 0),
                "n_features": len(feature_names),
                "cv_folds": ml_settings.cv_folds,
                "random_seed": ml_settings.random_seed,
            }
            if hasattr(clf, "n_estimators"):
                params["n_estimators"] = clf.n_estimators
            if hasattr(clf, "max_depth"):
                params["max_depth"] = str(clf.max_depth)
            mlflow.log_params(params)

            # 2. Log Metrics
            metrics = metadata.get("metrics", {})
            for k, v in metrics.items():
                if isinstance(v, (int, float)):
                    mlflow.log_metric(k, float(v))

            # 3. Log Feature Importances as Metrics
            feat_imp = metadata.get("feature_importances", {})
            for feat, imp in list(feat_imp.items())[:10]:
                mlflow.log_metric(f"feat_imp_{feat}", float(imp))

            # 4. Log Model Artifact — use name="model" (MLflow 3.x canonical API)
            # skops_trusted_types: explicitly trust sklearn.tree._tree.Tree which backs
            # RandomForestClassifier's DecisionTree nodes. This is safe for models we
            # serialized ourselves; never use for untrusted external files.
            mlflow.sklearn.log_model(
                sk_model=pipeline,
                name="model",
                # Only types referenced by models created in this training code.
                # The fold-local imputer serializes its observed dtype explicitly.
                skops_trusted_types=["sklearn.tree._tree.Tree", "numpy.dtype"],
            )

            # 5. Log Sidecar Artifacts (metadata, SHAP summary if present)
            if extra_artifacts:
                for art in extra_artifacts:
                    if art.exists():
                        mlflow.log_artifact(str(art), artifact_path="sidecars")

            # 6. Set Tags
            mlflow.set_tag("platform", "GenomeFlow")
            mlflow.set_tag("task", "genomic_survival_prediction")
            mlflow.set_tag("reference_genome", "GRCh38")

            run_id = run.info.run_id
            logger.info("Successfully logged MLflow run: run_id=%s, experiment=%s", run_id, exp_name)
            return run_id
    except Exception as err:  # noqa: BLE001
        logger.warning("MLflow logging skipped/failed (is tracking server running?): %s", err)
        return None
