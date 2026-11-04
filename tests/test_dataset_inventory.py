import asyncio
import json

import httpx
from fastapi import FastAPI

from api import datasets
from api.routers.evidence import router


def test_inventory_preserves_missing_corrupt_and_zero_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(datasets, "PROJECT_ROOT", tmp_path)
    (tmp_path / "contracts").mkdir()
    (tmp_path / "contracts/data_source_registry.json").write_text(json.dumps({"sources": [
        {"source_id": "clinvar"}, {"source_id": "cbioportal"},
    ]}))
    silver = tmp_path / "data_lake/silver/clinvar"
    silver.mkdir(parents=True)
    (silver / "part.parquet").touch()
    (silver / "_lineage.json").write_text(json.dumps({"rows_in": 0, "rows_out": 0}))
    broken = tmp_path / "data_lake/silver/cbioportal_clinical"
    broken.mkdir()
    (broken / "_lineage.json").write_text("broken")
    result = datasets.build_dataset_inventory()
    clinvar, cbio = result["datasets"]
    assert clinvar["freshness_status"] == "unknown"
    assert clinvar["collections"][0]["rows_out"] == 0
    assert clinvar["collections"][0]["silver_available"] is True
    assert [item["lineage_status"] for item in cbio["collections"]] == ["unreadable", "missing"]
    assert cbio["collections"][1]["rows_out"] is None


def test_dataset_inventory_http_contract(monkeypatch):
    from api.routers import evidence

    expected = {"datasets": [], "registry_artifact": "contracts/data_source_registry.json"}
    monkeypatch.setattr(evidence, "build_dataset_inventory", lambda: expected)
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    async def request():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
            response = await client.get("/api/v1/evidence/datasets")
            assert response.status_code == 200
            assert response.json() == expected

    asyncio.run(request())
