"""
GenomeFlow Main FastAPI Application Entry Point — Phase 14.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from api.config import api_settings
from api.observability import JSONFormatter, RequestObservabilityMiddleware, metrics
from api.routers import (
    analytics,
    evidence,
    expression,
    health,
    knowledge,
    platform,
    predict,
    variants,
)
from api.security import SecurityHeadersMiddleware

logging.basicConfig(
    level=logging.INFO,
)
for handler in logging.getLogger().handlers:
    handler.setFormatter(JSONFormatter())
logger = logging.getLogger("genomeflow_api")

app = FastAPI(
    title=api_settings.app_name,
    version=api_settings.app_version,
    description=(
        "GenomeFlow End-to-End Big Data Engineering & Genomic Analytics REST API. "
        "Provides endpoints for genomic variant searches, GTEx tissue expression profiles, "
        "materialized gold star-schema analytics views, and real-time ML outcome inference."
    ),
    docs_url="/docs" if api_settings.enable_api_docs else None,
    redoc_url="/redoc" if api_settings.enable_api_docs else None,
    openapi_url="/openapi.json" if api_settings.enable_api_docs else None,
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=api_settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)
app.add_middleware(RequestObservabilityMiddleware)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=api_settings.trusted_hosts)
# Wrap host rejection too, so early 400 responses retain security/no-store headers.
app.add_middleware(SecurityHeadersMiddleware, enable_hsts=api_settings.enable_hsts)

# Register router modules under API prefix /api/v1
app.include_router(health.router)  # /health & /version at root
app.include_router(analytics.router, prefix=api_settings.api_prefix)
app.include_router(variants.router, prefix=api_settings.api_prefix)
app.include_router(expression.router, prefix=api_settings.api_prefix)
app.include_router(evidence.router, prefix=api_settings.api_prefix)
app.include_router(knowledge.router, prefix=api_settings.api_prefix)
app.include_router(predict.router, prefix=api_settings.api_prefix)
app.include_router(platform.router, prefix=api_settings.api_prefix)


@app.get("/")
def root_summary():
    """Root metadata endpoint directing users to OpenAPI documentation."""
    return {
        "app_name": api_settings.app_name,
        "version": api_settings.app_version,
        "documentation_url": "/docs",
        "health_check_url": "/health",
        "api_v1_prefix": api_settings.api_prefix,
    }


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics() -> Response:
    """Exposes process-local Prometheus text metrics for a scraper."""
    return Response(content=metrics.render_prometheus(), media_type="text/plain; version=0.0.4")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="127.0.0.1", port=8000, reload=True)
