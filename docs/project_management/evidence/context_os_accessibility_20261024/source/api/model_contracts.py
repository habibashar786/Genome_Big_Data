"""Read-only model selection and unit contracts; never trains or promotes models."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fastapi import HTTPException

from api.config import api_settings

LABELS = {"active": "Existing research model", "local_multiomic": "Local multi-omic preview"}


def model_directory(identity: str) -> Path | None:
    if identity == "active":
        return api_settings.model_dir
    if identity == "local_multiomic":
        return api_settings.research_model_dir
    raise HTTPException(status_code=422, detail="Unknown model selection")


def model_snapshot(identity: str) -> tuple[dict, dict, Path]:
    directory = model_directory(identity)
    if directory is None:
        raise HTTPException(status_code=503, detail="Local multi-omic preview is not configured")
    try:
        model = directory/"survival_classifier.joblib"
        metadata_path = directory/"_model_metadata.json"
        digest = hashlib.sha256(model.read_bytes()).hexdigest()
        metadata = json.loads(metadata_path.read_text())
        features = metadata["feature_names"]
        if not features or len(features) != len(set(features)) or not all(isinstance(f, str) for f in features):
            raise ValueError("Missing or invalid feature contract")
        if any(f not in {"age_at_diagnosis", "mutation_count"} and not f.startswith(("mut_", "expr_")) for f in features):
            raise ValueError("Unsupported feature contract")
        rsem = [f.removeprefix("expr_rsem_") for f in features if f.startswith("expr_rsem_")]
        tpm = [f.removeprefix("expr_") for f in features if f.startswith("expr_") and not f.startswith("expr_rsem_")]
        if rsem and tpm:
            raise ValueError("Mixed expression units in model artifact")
        unit = "RSEM_normalized" if rsem else "TPM" if tpm else None
        declared = metadata.get("input_contract", {}).get("expression_unit")
        if declared is not None and declared != unit:
            raise ValueError("Artifact unit disagrees with its feature contract")
        manifest_path = directory/"run_manifest.json"
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        if identity == "local_multiomic":
            if unit != "RSEM_normalized" or manifest.get("artifacts", {}).get("model", {}).get("sha256") != digest:
                raise ValueError("Preview requires a hash-verified RSEM model manifest")
            expected_metadata = manifest.get("artifacts", {}).get("metadata", {}).get("sha256")
            if expected_metadata != hashlib.sha256(metadata_path.read_bytes()).hexdigest():
                raise ValueError("Preview metadata hash mismatch")
            for key, filename in [("evaluation", "evaluation_report.json"), ("xai_background", "explanation_background.csv")]:
                if manifest.get("artifacts", {}).get(key, {}).get("sha256") != hashlib.sha256((directory/filename).read_bytes()).hexdigest():
                    raise ValueError("Preview supporting artifact hash mismatch")
        descriptor = {"model_id": identity, "label": LABELS[identity], "available": True,
            "model_sha256": digest, "expression_unit": unit,
            "expression_genes": rsem or tpm,
            "mutation_genes": [f.removeprefix("mut_") for f in features if f.startswith("mut_")],
            "input_profile": metadata.get("input_contract", {}).get("profile", "legacy_not_recorded"),
            "promotion_status": manifest.get("promotion_status", "not_recorded"),
            "expression_policy": "complete_panel_required" if rsem else "legacy_zero_defaults_reported" if tpm else "not_used"}
        return descriptor, metadata, directory
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=503, detail="Model artifact or input contract is unavailable or inconsistent") from exc


def available_models() -> list[dict]:
    results = []
    for identity, label in LABELS.items():
        try:
            descriptor, _metadata, _directory = model_snapshot(identity)
            results.append(descriptor)
        except HTTPException as exc:
            results.append({"model_id": identity, "label": label, "available": False, "reason": exc.detail})
    return results
