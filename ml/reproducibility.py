"""Persisted reproducibility manifest for a trained GenomeFlow model run."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from api.config import PROJECT_ROOT


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _git_revision() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=PROJECT_ROOT, text=True, capture_output=True, check=True
        )
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unrecorded"


def write_run_manifest(target_dir: Path, metadata: dict[str, Any], evaluation: dict[str, Any]) -> dict[str, Any]:
    """Writes a deterministic audit record; it deliberately never promotes a run."""
    artifact_paths = {
        "model": target_dir / "survival_classifier.joblib",
        "metadata": target_dir / "_model_metadata.json",
        "evaluation": target_dir / "evaluation_report.json",
        "xai_background": target_dir / "explanation_background.csv",
        "shap": target_dir / "shap_summary.json",
        "source_registry": PROJECT_ROOT / "contracts" / "data_source_registry.json",
        "requirements": PROJECT_ROOT / "requirements.txt",
    }
    def manifest_path(path: Path) -> str:
        """Keep repository paths portable and support externally supplied output dirs."""
        try:
            relative = path.relative_to(PROJECT_ROOT)
        except ValueError:
            relative = path.relative_to(target_dir)
        return str(relative).replace("\\", "/")

    artifacts = {
        name: {"path": manifest_path(path), "sha256": _sha256(path)}
        for name, path in artifact_paths.items()
        if path.exists()
    }
    reproducible_fields_present = all((
        evaluation.get("cv_folds") is not None,
        evaluation.get("evaluation_type") is not None,
        evaluation.get("claim_level") is not None,
        metadata.get("explanation_methods", {}).get("random_seed") is not None,
    ))
    manifest = {
        "schema_version": "1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_revision": _git_revision(),
        "model_type": metadata.get("model_type"),
        "trained_at_utc": metadata.get("trained_at_utc"),
        "dataset_context": metadata.get("input_contract") or "not_recorded",
        "random_seed": metadata.get("explanation_methods", {}).get("random_seed"),
        "cv_folds": evaluation.get("cv_folds"),
        "evaluation_type": evaluation.get("evaluation_type"),
        "claim_level": evaluation.get("claim_level"),
        "artifacts": artifacts,
        "reproducibility_status": "recorded" if reproducible_fields_present else "incomplete",
        "promotion_status": "research_only_not_promoted",
        "promotion_blockers": [
            "Locked split/holdout registration and independent source-release review have not been recorded.",
            "Independent scientific and clinical review has not been recorded.",
        ],
    }
    (target_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest
