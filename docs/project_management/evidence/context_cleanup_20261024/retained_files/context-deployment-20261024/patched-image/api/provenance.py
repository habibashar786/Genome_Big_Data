"""Small helpers for surfacing source lineage with API results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from api.config import PROJECT_ROOT


def source_provenance(source_name: str, artifact: Path) -> dict[str, Any]:
    lineage_path = PROJECT_ROOT / "data_lake" / "silver" / source_name / "_lineage.json"
    lineage = json.loads(lineage_path.read_text()) if lineage_path.exists() else {}
    return {
        "mode": "gold" if artifact.exists() else "unavailable",
        "source_name": lineage.get("source_name", source_name),
        "source_artifact": artifact.relative_to(PROJECT_ROOT).as_posix(),
        "lineage_recorded_at_utc": lineage.get("promoted_at_utc"),
        "source_rows_out": lineage.get("rows_out"),
        "reference_build": "GRCh38",
        "disclaimer": "Research data provenance only. Variant classifications and expression values are not clinical interpretation or patient-specific advice.",
    }
