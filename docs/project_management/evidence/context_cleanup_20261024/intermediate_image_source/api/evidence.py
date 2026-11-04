"""Hash-backed evidence manifest and explicit research-only quality gates."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from api.config import PROJECT_ROOT, api_settings
from api.knowledge import DOCUMENTS
from data_quality.checks import run_all_checks


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _artifact(identifier: str, kind: str, path: Path, display_path: str) -> dict[str, Any]:
    if not path.exists():
        return {"id": identifier, "kind": kind, "path": display_path, "status": "missing"}
    stat = path.stat()
    return {
        "id": identifier,
        "kind": kind,
        "path": display_path,
        "status": "available",
        "sha256": _sha256(path),
        "bytes": stat.st_size,
        "modified_at_utc": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
    }


def build_evidence_manifest() -> dict[str, Any]:
    """Builds an in-memory manifest; it cannot promote a research artifact."""
    model_dir = api_settings.model_dir
    artifacts = [
        _artifact("source_registry", "source_registry", PROJECT_ROOT / "contracts" / "data_source_registry.json", "contracts/data_source_registry.json"),
        _artifact("gene_cross_reference_schema", "governance_contract", PROJECT_ROOT / "contracts" / "gene_cross_reference.schema.json", "contracts/gene_cross_reference.schema.json"),
        _artifact("gene_cross_reference_ledger", "governance_ledger", PROJECT_ROOT / "data_governance" / "gene_cross_reference.csv", "data_governance/gene_cross_reference.csv"),
        _artifact("model", "model", model_dir / "survival_classifier.joblib", "data_lake/gold/ml_models/survival_classifier.joblib"),
        _artifact("model_metadata", "metadata", model_dir / "_model_metadata.json", "data_lake/gold/ml_models/_model_metadata.json"),
        _artifact("evaluation", "evaluation", model_dir / "evaluation_report.json", "data_lake/gold/ml_models/evaluation_report.json"),
        _artifact("run_manifest", "reproducibility_manifest", model_dir / "run_manifest.json", "data_lake/gold/ml_models/run_manifest.json"),
        _artifact("xai_background", "xai_background", model_dir / "explanation_background.csv", "data_lake/gold/ml_models/explanation_background.csv"),
        _artifact("shap_summary", "xai_summary", model_dir / "shap_summary.json", "data_lake/gold/ml_models/shap_summary.json"),
    ]
    artifacts.extend(
        _artifact(document.source_id, "knowledge_source", document.path, document.relative_path)
        for document in DOCUMENTS
    )

    metadata_path = model_dir / "_model_metadata.json"
    evaluation_path = model_dir / "evaluation_report.json"
    metadata = json.loads(metadata_path.read_text()) if metadata_path.exists() else {}
    evaluation = json.loads(evaluation_path.read_text()) if evaluation_path.exists() else {}
    run_manifest_path = model_dir / "run_manifest.json"
    run_manifest = json.loads(run_manifest_path.read_text()) if run_manifest_path.exists() else {}
    all_artifacts_present = all(item["status"] == "available" for item in artifacts)
    evaluation_ready = all(key in evaluation for key in ("evaluation_type", "roc_auc", "confusion_matrix", "candidate_comparison"))
    reproducible_metadata = bool(metadata.get("feature_names") and metadata.get("explanation_methods", {}).get("random_seed") is not None)
    research_only = evaluation.get("claim_level") == "exploratory_research_only" and bool(evaluation.get("disclaimer"))
    reproducibility_ready = run_manifest.get("reproducibility_status") == "recorded" and bool(run_manifest.get("code_revision"))
    gates = [
        {"name": "artifact_integrity", "status": "passed" if all_artifacts_present else "failed", "evidence": "All required local artifacts have a current SHA-256 entry." if all_artifacts_present else "One or more required artifacts are missing."},
        {"name": "evaluation_evidence", "status": "passed" if evaluation_ready else "failed", "evidence": "OOF evaluation, confusion matrix, ROC-AUC, and candidate comparison are present." if evaluation_ready else "Evaluation artifact is incomplete."},
        {"name": "reproducibility_metadata", "status": "passed" if reproducible_metadata else "failed", "evidence": "Feature set and deterministic explanation seed are recorded." if reproducible_metadata else "Model metadata lacks required reproducibility fields."},
        {"name": "reproducibility_manifest", "status": "passed" if reproducibility_ready else "blocked", "evidence": "Code revision, artifact fingerprints, and run metadata are recorded." if reproducibility_ready else "Train a model with the current manifest-enabled pipeline before reproducibility can be assessed."},
        {"name": "safety_claims", "status": "passed" if research_only else "failed", "evidence": "The evaluation artifact is explicitly research-only with a disclaimer." if research_only else "Research-only claim controls are missing."},
        {"name": "promotion_review", "status": "blocked", "evidence": "No independent review or deployment promotion has been recorded; the artifact remains research-only."},
    ]
    manifest_core = {"schema_version": "1.0", "artifacts": artifacts, "quality_gates": gates, "promotion_status": "research_only_not_promoted"}
    manifest_id = hashlib.sha256(json.dumps(manifest_core, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    return {
        "manifest_id": f"evidence-{manifest_id}",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        **manifest_core,
        "limitations": [
            "Hashes establish local file identity, not external-data licensing or scientific validity.",
            "A passing technical gate does not establish clinical validity, safety, efficacy, causality, or approval.",
        ],
    }


def build_data_quality_report() -> dict[str, Any]:
    """Runs the existing data-contract checks without changing stored data."""
    checks = [check.model_dump() for check in run_all_checks()]
    statuses = {check["status"] for check in checks}
    overall_status = "fail" if "fail" in statuses else "warn" if "warn" in statuses else "pass"
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "overall_status": overall_status,
        "checks": checks,
        "limitations": "A pass or warning is a technical data-contract result only; it does not establish clinical validity, source licensing, or scientific fitness for use.",
    }
