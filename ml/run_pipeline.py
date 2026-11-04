"""
GenomeFlow ML Pipeline Orchestrator & CLI Runner — Phase 12.

Executes end-to-end Machine Learning pipeline:
1. Loads Gold data lake tables / analytics views.
2. Performs multi-omic feature engineering.
3. Evaluates models via 5-Fold Stratified Cross-Validation.
4. Serializes trained model pipeline and metadata sidecar.
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ml.config import ml_settings
from ml.evaluate import print_feature_importance_summary
from ml.explainability import compute_shap_explanations
from ml.feature_engineering import create_feature_matrix, load_gold_tables
from ml.model_trainer import log_mlflow_run, train_and_save_model
from ml.reproducibility import write_run_manifest

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ml_run_pipeline")


def generate_synthetic_gold_if_missing() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Generates realistic dev-tier synthetic subject, mutation, and expression datasets
    if gold tables are absent in local environment.
    """
    logger.info("Gold tables not found; generating synthetic dev-tier dataset for ML pipeline...")
    np.random.seed(ml_settings.random_seed)

    n_subjects = 100
    subjects = [f"SUBJ_{i:04d}" for i in range(1, n_subjects + 1)]
    genes = ml_settings.driver_gene_panel

    # Synthetic Subjects
    df_subj = pd.DataFrame({
        "subject_key": subjects,
        "age_at_diagnosis": np.random.normal(58, 12, size=n_subjects).round(1),
        "os_status": np.random.choice(["0:LIVING", "1:DECEASED"], size=n_subjects, p=[0.65, 0.35]),
    })

    # Synthetic Mutations
    mut_rows = []
    for s in subjects:
        n_muts = np.random.poisson(3)
        chosen_genes = np.random.choice(genes, size=min(n_muts, len(genes)), replace=False)
        for g in chosen_genes:
            mut_rows.append({"subject_key": s, "hgnc_symbol": g, "variant_classification": "Missense_Mutation"})
    df_mut = pd.DataFrame(mut_rows)

    # Synthetic Expression
    expr_rows = []
    for s in subjects:
        for g in genes:
            base_tpm = np.random.exponential(25.0)
            expr_rows.append({"subject_key": s, "hgnc_symbol": g, "tpm": round(base_tpm, 2)})
    df_expr = pd.DataFrame(expr_rows)

    return df_subj, df_mut, df_expr


def run_ml_pipeline(
    gold_dir: Path | None = None,
    output_dir: Path | None = None,
    model_type: str = "random_forest",
    allow_synthetic: bool = False,
    input_profile: str | None = None,
) -> Path:
    """
    Executes full Phase 12 ML workflow.
    """
    logger.info("Starting GenomeFlow Phase 12 Machine Learning Pipeline...")

    df_subj, df_mut, df_expr = load_gold_tables(gold_dir)
    synthetic_used = False

    if df_subj.empty:
        if not allow_synthetic:
            raise ValueError("Gold subject data is missing or empty; synthetic training requires allow_synthetic=True.")
        df_subj, df_mut, df_expr = generate_synthetic_gold_if_missing()
        synthetic_used = True

    # Step 1: Feature Engineering
    X, y, feature_names = create_feature_matrix(df_subj, df_mut, df_expr,
        input_profile=input_profile or ml_settings.ml_input_profile)
    X.attrs["input_contract"]["synthetic_data"] = synthetic_used
    source_root = gold_dir or ml_settings.gold_root
    X.attrs["input_contract"]["gold_input_sha256"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for name in ("dim_subject", "dim_gene", "fact_mutation", "fact_expression", "fact_subject_expression", "fact_subject_mutation")
        for p in [source_root / f"{name}.parquet"] if p.is_file()}

    # Step 2: Training & Serialization
    pipeline, metadata = train_and_save_model(
        X=X,
        y=y,
        feature_names=feature_names,
        output_dir=output_dir,
        model_type=model_type,
    )

    # Step 3: Feature Importance Logging
    if metadata.get("feature_importances"):
        print_feature_importance_summary(metadata["feature_importances"])

    # Step 4: SHAP Explainability & Attribution
    out_dir = output_dir or ml_settings.model_output_dir
    model_file = out_dir / "survival_classifier.joblib"
    compute_shap_explanations(model_path=model_file, X=X, output_dir=out_dir)
    write_run_manifest(out_dir, metadata, json.loads((out_dir / "evaluation_report.json").read_text()))

    # Step 5: MLOps & Experiment Tracking (Phase 18)
    if ml_settings.mlflow_enabled:
        metadata_file = out_dir / "_model_metadata.json"
        shap_file = out_dir / "shap_summary.json"
        log_mlflow_run(
            pipeline=pipeline,
            metadata=metadata,
            feature_names=feature_names,
            model_type=model_type,
            extra_artifacts=[metadata_file, shap_file],
        )

    logger.info("ML Pipeline execution complete. Model saved at %s", model_file)
    return model_file



if __name__ == "__main__":
    run_ml_pipeline()
