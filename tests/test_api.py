"""
Unit & Integration Tests for GenomeFlow FastAPI REST API (Phase 14).
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.main import app
from api.observability import (
    RequestMetrics,
    RequestObservabilityMiddleware,
    safe_request_id,
)
from api.routers import platform

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "app_name" in data
    assert "documentation_url" in data
    assert data["documentation_url"] == "/docs"


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "timestamp_utc" in data


def test_version_endpoint():
    response = client.get("/version")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data


def test_platform_status_reports_connected_services(monkeypatch):
    monkeypatch.setattr(
        platform,
        "_http_check",
        lambda name, _internal, public: {
            "name": name, "status": "healthy", "latency_ms": 1, "url": public, "error": None,
        },
    )
    monkeypatch.setattr(
        platform,
        "_tcp_check",
        lambda name, _host, _port: {
            "name": name, "status": "healthy", "latency_ms": 1, "url": None, "error": None,
        },
    )
    response = client.get("/api/v1/platform/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["healthy_services"] == data["total_services"] == 7
    assert data["roadmap"]["completed"] == 21
    assert data["verification"]["status"] == "unavailable"
    assert data["verification"]["python_tests"] is None
    assert data["verification"]["known_vulnerabilities"] is None


def test_metrics_endpoint_includes_request_counters_and_request_id():
    response = client.get("/health", headers={"X-Request-ID": "test-request-id"})
    assert response.headers["X-Request-ID"] == "test-request-id"

    metrics_response = client.get("/metrics")
    assert metrics_response.status_code == 200
    assert "genomeflow_http_requests_total" in metrics_response.text
    assert 'path="/health"' in metrics_response.text


def test_request_metrics_render_status_and_duration():
    isolated_metrics = RequestMetrics()
    isolated_metrics.observe("GET", "/health", 200, 0.125)
    rendered = isolated_metrics.render_prometheus()
    assert 'method="GET",path="/health",status="200"' in rendered
    assert "genomeflow_http_request_duration_seconds_total" in rendered
    assert "0.125000" in rendered


def test_security_headers_and_explicit_cors_policy():
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "camera=()" in response.headers["permissions-policy"]

    rejected = client.get("/health", headers={"Origin": "https://untrusted.example"})
    assert "access-control-allow-origin" not in rejected.headers


def test_unsafe_request_id_is_replaced():
    unsafe = "bad\nforged-log-entry"
    response = client.get("/health", headers={"X-Request-ID": unsafe})
    returned = response.headers["X-Request-ID"]
    assert returned != unsafe
    assert safe_request_id("valid-request_123") == "valid-request_123"
    assert len(returned) == 32


def test_rejected_host_retains_security_and_no_store_headers():
    response = client.get('/health', headers={'Host': 'untrusted.example'})
    assert response.status_code == 400
    assert response.headers['Cache-Control'] == 'no-store'
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    assert response.headers['X-Frame-Options'] == 'DENY'
    assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']


def test_observability_records_unhandled_failures(caplog):
    failing_app = FastAPI()
    failing_app.add_middleware(RequestObservabilityMiddleware)

    @failing_app.get("/explode")
    def explode():
        raise RuntimeError("expected test failure")

    with (
        TestClient(failing_app, raise_server_exceptions=False) as failing_client,
        caplog.at_level("ERROR", logger="genomeflow_api.request"),
    ):
        response = failing_client.get("/explode", headers={"X-Request-ID": "failure-id"})

    assert response.status_code == 500
    assert any(
        record.message == "request_failed" and record.request_id == "failure-id"
        for record in caplog.records
    )


def test_list_analytics_views():
    response = client.get("/api/v1/analytics/views")
    assert response.status_code == 200
    data = response.json()
    assert "available_views" in data
    assert data["total_views"] == len(data["available_views"])
    assert data["total_views"] > 0


def test_get_analytics_view_data():
    response = client.get("/api/v1/analytics/views/gene_cross_fact_rollup?limit=5")
    assert response.status_code == 200
    data = response.json()
    assert data["view_name"] == "gene_cross_fact_rollup"
    assert "data" in data


def test_get_invalid_analytics_view():
    response = client.get("/api/v1/analytics/views/non_existent_view")
    assert response.status_code == 404


def test_variant_search_endpoint():
    response = client.get("/api/v1/variants/search?gene=TP53")
    assert response.status_code == 200
    data = response.json()
    assert "variants" in data
    assert data["provenance"]["mode"] in {"gold", "unavailable"}
    assert data["query_symbol"] == "TP53"


def test_tissue_expression_endpoint():
    response = client.get("/api/v1/expression/tissue?gene=BRCA1")
    assert response.status_code == 200
    data = response.json()
    assert "records" in data
    assert data["provenance"]["mode"] in {"gold", "unavailable"}
    assert data["query_symbol"] == "BRCA1"


def test_survival_prediction_endpoint():
    payload = {
        "age_at_diagnosis": 64.0,
        "mutation_count": 5,
        "somatic_mutations": ["TP53", "BRCA1"],
        "gene_expression_tpm": {"TP53": 12.5, "BRCA1": 45.0},
    }
    response = client.post("/api/v1/predict/survival", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "predicted_status" in data
    assert data["predicted_status"] in ["DECEASED", "LIVING"]
    assert "survival_probability" in data
    assert 0.0 <= data["survival_probability"] <= 1.0
    assert "top_feature_attributions" in data
    assert {item["method"] for item in data["local_explanations"]} == {"SHAP", "LIME"}
    assert "disclaimer" in data


def test_model_evaluation_endpoint():
    response = client.get("/api/v1/predict/evaluation")
    # A dashboard must distinguish a missing evidence artifact from a result.
    assert response.status_code in {200, 404}
    if response.status_code == 200:
        data = response.json()
        assert data["evaluation_type"] == "stratified_out_of_fold"
        assert "confusion_matrix" in data
    else:
        assert "No persisted evaluation artifact" in response.json()["detail"]


def test_grounded_knowledge_endpoint_returns_repository_citations():
    response = client.post("/api/v1/knowledge/ask", json={"question": "How are SHAP and LIME explanations handled?"})
    assert response.status_code == 200
    data = response.json()
    assert data["response_type"] == "grounded_repository_answer"
    assert data["citations"]
    assert all(citation["path"].endswith(".md") for citation in data["citations"])


def test_grounded_knowledge_endpoint_refuses_clinical_advice():
    response = client.post("/api/v1/knowledge/ask", json={"question": "What treatment should a patient receive?"})
    assert response.status_code == 200
    data = response.json()
    assert data["response_type"] == "safety_refusal"
    assert data["citations"] == []


def test_evidence_manifest_is_hash_backed_and_not_promoted():
    response = client.get("/api/v1/evidence/manifest")
    assert response.status_code == 200
    data = response.json()
    assert data["manifest_id"].startswith("evidence-")
    assert data["promotion_status"] == "research_only_not_promoted"
    assert any(item["id"] == "evaluation" for item in data["artifacts"])
    assert any(gate["name"] == "promotion_review" and gate["status"] == "blocked" for gate in data["quality_gates"])


def test_live_data_quality_endpoint_reports_existing_contract_checks():
    response = client.get("/api/v1/evidence/data-quality")
    assert response.status_code == 200
    data = response.json()
    assert data["overall_status"] in {"pass", "warn", "fail"}
    assert any(check["check_name"] == "reference_build_consistency" for check in data["checks"])
    resolution_checks = [check for check in data["checks"] if check["check_name"] == "gene_key_resolution"]
    assert all("Diagnostic:" in check["details"] for check in resolution_checks)


def test_gene_resolution_review_is_non_mutating_and_lists_candidates():
    response = client.get("/api/v1/evidence/gene-resolution-review")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "review_required"
    assert data["application_status"] == "no approved mapping has been applied to gold facts"
    assert data["variant_symbol_candidates"]
    assert data["expression_id_candidates"]
