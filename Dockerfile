# ─────────────────────────────────────────────
# GenomeFlow — FastAPI Service Dockerfile
# Phase 16: Docker & docker-compose
# ─────────────────────────────────────────────
#
# Multi-stage build:
#   stage 1 (builder) — install Python deps into a venv
#   stage 2 (runtime) — copy only the venv + src; no build tools
#
# Why slim-trixie? Smaller attack surface than full Debian, yet
# compatible with the C-extension wheels used by pyarrow, scikit-learn,
# and shap.  Alpine is avoided because those wheels don't ship musl builds.

# ── Stage 1: build ───────────────────────────
FROM python:3.12-slim-trixie@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704 AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# System deps needed to compile some wheel C-extensions
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        gcc \
        libffi-dev \
        libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Create isolated venv inside build stage
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy only the requirements first (Docker layer caching)
COPY requirements-api.lock.txt .

# Install API-only subset of requirements (skip Airflow/Spark/Kafka
# which are not needed in the API container)
RUN pip install -r requirements-api.lock.txt

# ── Stage 2: runtime ─────────────────────────
FROM python:3.12-slim-trixie@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704 AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    # Application environment defaults (override via docker-compose or .env)
    GENOMEFLOW_LOG_LEVEL=INFO \
    GENOMEFLOW_DATA_LAKE_ROOT=/app/data_lake

# Runtime security updates and native wheel support
RUN apt-get update && apt-get upgrade -y --no-install-recommends && apt-get install -y --no-install-recommends libgomp1 libstdc++6 && rm -rf /var/lib/apt/lists/*

# Non-root user for security
RUN groupadd --gid 1001 appgroup && \
    useradd  --uid 1001 --gid appgroup --shell /bin/bash --create-home appuser

WORKDIR /app

# Copy virtualenv from builder
COPY --from=builder /opt/venv /opt/venv

# Runtime serves requests; package installation belongs to the builder. Remove
# both installers and their vendored dependencies, preserving application deps.
RUN /usr/local/bin/python -m pip uninstall -y pip && \
    /opt/venv/bin/python -m pip uninstall -y pip

# Copy application source (only what the API needs)
COPY api/           ./api/
COPY ml/            ./ml/
COPY analytics/     ./analytics/
COPY data_quality/  ./data_quality/
COPY data_ingestion/ ./data_ingestion/
COPY data_transformation/ ./data_transformation/
COPY contracts/     ./contracts/
COPY data_governance/ ./data_governance/
# Keep the knowledge API's explicit document allowlist. Historical review/SBOM
# archives remain in the workspace, outside the deployable application image.
COPY docs/project_management/ml_xai_product_acceptance.md docs/project_management/roadmap_gantt.md ./docs/project_management/
COPY docs/architecture/mlops_design.md docs/architecture/observability_design.md ./docs/architecture/
COPY docs/data_governance/gene_resolution_policy.md ./docs/data_governance/
COPY PROJECT_SCOPE.md ./PROJECT_SCOPE.md
RUN mkdir -p /app/data_lake

# Health-check: FastAPI /health endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Switch to non-root
USER appuser

EXPOSE 8000

# Uvicorn with 2 workers — scale via docker-compose replicas for prod
CMD ["uvicorn", "api.main:app", "--no-server-header", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2", \
     "--log-level", "info"]
