"""
ML Prediction & Inference Router — Phase 14.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Literal

import joblib
import pandas as pd
from fastapi import APIRouter, HTTPException

from api.config import api_settings
from api.dependencies import (
    get_evaluation_artifact,
)
from api.model_contracts import available_models, model_snapshot
from api.schemas import (
    FeatureContribution,
    LocalExplanation,
    SurvivalPredictionRequest,
    SurvivalPredictionResponse,
)
from ml.local_explanations import explain_local_prediction

router = APIRouter(prefix="/predict", tags=["Machine Learning Inference"])


@router.get("/models")
def prediction_models() -> dict:
    return {"models": available_models()}


@router.get("/evaluation")
def get_model_evaluation(model_id: Literal["active", "local_multiomic"] = "active") -> dict:
    if model_id == "active":
        artifact = get_evaluation_artifact()
        if artifact is None:
            raise HTTPException(status_code=404, detail="No persisted evaluation artifact is available for the active model.")
        return artifact
    contract, _metadata, directory = model_snapshot(model_id)
    return {**json.loads((directory / "evaluation_report.json").read_text()), "model_contract": contract}


@router.post("/survival", response_model=SurvivalPredictionResponse)
def predict_survival_outcome(payload: SurvivalPredictionRequest) -> SurvivalPredictionResponse:
    """
    Performs real-time genomic survival outcome prediction and extracts top feature attributions.
    """
    contract, metadata, directory = model_snapshot(payload.model_id)
    if payload.model_sha256 and payload.model_sha256 != contract["model_sha256"]:
        raise HTTPException(status_code=409, detail="Model changed; reload its input contract before submitting")
    if payload.model_id == "local_multiomic" and not payload.model_sha256:
        raise HTTPException(status_code=422, detail="Select the preview model's current SHA-256 before submitting")
    unit = contract["expression_unit"]
    supplied = payload.gene_expression_rsem if unit == "RSEM_normalized" else payload.gene_expression_tpm
    wrong_unit = payload.gene_expression_tpm if unit == "RSEM_normalized" else payload.gene_expression_rsem
    if wrong_unit or (unit is None and supplied):
        raise HTTPException(status_code=422, detail=f"Selected model expects {unit or 'no expression values'}; expression units cannot be converted")
    unknown = set(supplied) - set(contract["expression_genes"])
    if unknown:
        raise HTTPException(status_code=422, detail=f"Expression genes outside this model panel: {sorted(unknown)}")
    missing = sorted(set(contract["expression_genes"]) - set(supplied))
    if unit == "RSEM_normalized" and missing:
        raise HTTPException(status_code=422, detail=f"RSEM requires measured values for the complete panel; missing: {missing}")
    if any(g.strip().upper() not in contract["mutation_genes"] for g in payload.somatic_mutations):
        raise HTTPException(status_code=422, detail="Somatic mutation gene is outside the selected model panel")

    feature_names = metadata.get(
        "feature_names",
        ["age_at_diagnosis", "mutation_count"] + [f"mut_{g}" for g in ["TP53", "BRCA1", "BRCA2", "EGFR", "KRAS", "PIK3CA", "PTEN", "MYC", "RB1", "BRAF", "ERBB2"]]
    )

    # Build single-sample feature row dict
    row_dict: dict[str, float] = {feat: 0.0 for feat in feature_names}
    row_dict["age_at_diagnosis"] = payload.age_at_diagnosis
    row_dict["mutation_count"] = float(payload.mutation_count)

    # Set somatic mutation binary flags
    for mut_gene in payload.somatic_mutations:
        col_name = f"mut_{mut_gene.strip().upper()}"
        if col_name in row_dict:
            row_dict[col_name] = 1.0

    # Preserve the selected artifact's unit; no RSEM/TPM conversion or substitution.
    prefix = "expr_rsem_" if unit == "RSEM_normalized" else "expr_"
    for expr_gene, value in supplied.items():
        col_name = f"{prefix}{expr_gene}"
        if col_name in row_dict:
            row_dict[col_name] = float(value)

    # Construct single-row DataFrame
    X_single = pd.DataFrame([row_dict], columns=feature_names)
    pipeline = joblib.load(directory / "survival_classifier.joblib")
    if hashlib.sha256((directory / "survival_classifier.joblib").read_bytes()).hexdigest() != contract["model_sha256"]:
        raise HTTPException(status_code=409, detail="Model changed during the request; reload its input contract")

    # Run inference
    if hasattr(pipeline, "predict_proba"):
        probs = pipeline.predict_proba(X_single)[0]
        prob_deceased = float(probs[1]) if len(probs) > 1 else float(probs[0])
    else:
        raise HTTPException(status_code=503, detail="Selected model cannot provide a probability")

    if not math.isfinite(prob_deceased) or not 0 <= prob_deceased <= 1:
        raise HTTPException(status_code=503, detail="Selected model returned an invalid probability")
    pred_class = "DECEASED" if prob_deceased >= 0.5 else "LIVING"

    local_explanations = explain_local_prediction(
        pipeline,
        X_single,
        pd.read_csv(directory / metadata["explanation_background_artifact"])
        if metadata.get("explanation_background_artifact") and (directory / metadata["explanation_background_artifact"]).exists() else None,
        random_seed=metadata.get("explanation_methods", {}).get("random_seed", 42),
    )
    shap_result = next((item for item in local_explanations if item["method"] == "SHAP" and item["status"] == "available"), None)
    attributions = [FeatureContribution(**item) for item in shap_result["contributions"]] if shap_result else []

    return SurvivalPredictionResponse(
        model_id=payload.model_id, model_sha256=contract["model_sha256"], model_label=contract["label"],
        expression_unit=unit, promotion_status=contract["promotion_status"],
        input_contract={**contract, "legacy_zero_default_genes": missing if unit == "TPM" else [],
                        "submitted_expression": supplied},
        predicted_status=pred_class,
        survival_probability=round(prob_deceased, 4),
        risk_score=round(prob_deceased, 4),
        top_feature_attributions=attributions,
        local_explanations=[LocalExplanation(**item) for item in local_explanations],
        disclaimer=api_settings.disclaimer,
    )
