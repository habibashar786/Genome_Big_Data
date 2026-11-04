"""Read-only source inventory; recorded lineage is not a freshness guarantee."""

import json
from datetime import datetime, timezone

from api.config import PROJECT_ROOT


def build_dataset_inventory() -> dict:
    registry_path = PROJECT_ROOT / "contracts" / "data_source_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    datasets = []
    for source in registry["sources"]:
        names = (
            ["cbioportal_clinical", "cbioportal_mutation"]
            if source["source_id"] == "cbioportal"
            else [source["source_id"]]
        )
        collections = []
        for name in names:
            directory = PROJECT_ROOT / "data_lake" / "silver" / name
            lineage_path = directory / "_lineage.json"
            status, lineage = "missing", {}
            if lineage_path.exists():
                try:
                    lineage = json.loads(lineage_path.read_text(encoding="utf-8"))
                    if not isinstance(lineage, dict):
                        raise TypeError("Invalid lineage object")
                    status = "recorded"
                except (OSError, ValueError, TypeError):
                    status = "unreadable"
                    lineage = {}
            collections.append({
                "name": name,
                "silver_available": directory.exists() and next(directory.rglob("*.parquet"), None) is not None,
                "lineage_status": status,
                "lineage_artifact": lineage_path.relative_to(PROJECT_ROOT).as_posix(),
                "promoted_at_utc": lineage.get("promoted_at_utc"),
                "rows_in": lineage.get("rows_in"),
                "rows_out": lineage.get("rows_out"),
            })
        datasets.append({**source, "collections": collections, "freshness_status": "unknown"})
    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "registry_artifact": "contracts/data_source_registry.json",
        "datasets": datasets,
        "limitations": "Inventory reflects local silver files and recorded lineage, not publisher freshness, verified licensing, gold availability or scientific validity.",
    }
