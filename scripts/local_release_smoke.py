"""Read-only local serving/inference smoke checks; no pipeline/model writes."""

import json
import os
import time
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:3000"
RESULTS = []


def check(name, path, validate, payload=None):
    started = time.perf_counter()
    request = Request(BASE + path, data=json.dumps(payload).encode() if payload else None,
                      headers={"Content-Type": "application/json"} if payload else {})
    with urlopen(request, timeout=45) as response:
        data = json.load(response)
    summary = validate(data)
    RESULTS.append({"check": name, "status": "passed", "seconds": round(time.perf_counter() - started, 3), "summary": summary})
    print(f"{name}: passed", flush=True)


def health(data):
    assert data["status"] == "healthy"
    return {"status": data["status"], "version": data["version"]}


def inventory(data):
    expected = {"gtex_expression", "clinvar", "cbioportal", "ensembl"}
    core = [d for d in data["datasets"] if d["source_id"] in expected]
    assert {d["source_id"] for d in core} == expected
    assert all(c["silver_available"] for d in core for c in d["collections"])
    return {"registered_sources": len(data["datasets"]), "ready_core_sources": len(core),
            "additional_sources": [{"source_id": d["source_id"],
                "all_silver_available": all(c["silver_available"] for c in d["collections"])}
                for d in data["datasets"] if d["source_id"] not in expected]}


def variants(data):
    assert data["provenance"]["mode"] == "gold" and data["variants"]
    assert all(row["hgnc_symbol"] == "TP53" for row in data["variants"])
    return {"matches": data["total_matches"], "returned": len(data["variants"])}


def expression(data):
    assert data["provenance"]["mode"] == "gold" and data["records"]
    return {"records": data["total_records"], "returned": len(data["records"])}


def prediction(data):
    assert isinstance(data["risk_score"], (int, float)) and 0 <= data["risk_score"] <= 1
    assert {item["method"].lower() for item in data["local_explanations"]} == {"shap", "lime"}
    return {"risk_score": data["risk_score"], "explanations": [{"method": e["method"], "status": e["status"]} for e in data["local_explanations"]]}


def platform(data):
    assert data["healthy_services"] == data["total_services"] == 7
    assert data["verification"]["status"] == "unavailable"
    return {"healthy_services": data["healthy_services"], "services": [{"name": s["name"], "status": s["status"]} for s in data["services"]]}


def evaluation(data):
    assert 0 <= data["roc_auc"] <= 1
    return {"roc_auc": data["roc_auc"], "claim_level": data.get("claim_level")}


def manifest(data):
    assert data["promotion_status"] == "research_only_not_promoted"
    return {"manifest_id": data["manifest_id"], "available_artifacts": sum(a["status"] == "available" for a in data["artifacts"]), "artifacts": len(data["artifacts"])}


def knowledge(data):
    assert data["citations"]
    return {"response_type": data["response_type"], "citations": len(data["citations"])}


if __name__ == "__main__":
    try:
        check("health_proxy", "/health", health)
        check("platform_connectivity", "/api/v1/platform/status", platform)
        check("dataset_inventory", "/api/v1/evidence/datasets", inventory)
        check("variant_query", "/api/v1/variants/search?gene=TP53&limit=5", variants)
        check("expression_query", "/api/v1/expression/tissue?gene=TP53&limit=5", expression)
        check("persisted_evaluation", "/api/v1/predict/evaluation", evaluation)
        check("evidence_manifest", "/api/v1/evidence/manifest", manifest)
        check("knowledge_citations", "/api/v1/knowledge/ask", knowledge, {"question": "How are SHAP and LIME explanations handled?"})
        check("model_inference", "/api/v1/predict/survival", prediction, {
            "age_at_diagnosis": 62, "mutation_count": 5, "somatic_mutations": ["TP53"],
            "gene_expression_tpm": {"TP53": 10.2, "KRAS": 18.5, "EGFR": 9.1},
        })
    finally:
        target = Path(__file__).resolve().parents[1] / os.getenv(
            "GENOMEFLOW_SMOKE_OUTPUT", "docs/project_management/evidence/local_compose_20261021/smoke_results.json")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"base_url": BASE, "checks": RESULTS}, indent=2), encoding="utf-8")
