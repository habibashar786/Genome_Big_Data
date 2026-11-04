# GenomeFlow — CI/CD Pipeline & Testing Architecture
**Phase 17: Testing & CI/CD Pipeline**

---

## 1. Overview & Strategy

The GenomeFlow continuous integration (CI) pipeline guarantees code correctness, schema consistency, analytical reproducibility, and container readiness across all commits and pull requests. Because GenomeFlow is a multi-disciplinary platform spanning distributed data engineering (PySpark, Kafka), machine learning (scikit-learn, SHAP), backend services (FastAPI), and modern frontend (React/Vite), our CI strategy divides testing into four isolated and cached parallel workflows.

```mermaid
graph TD
    A[Git Push / PR] --> B[Job 1: Lint & Static Analysis]
    A --> D[Job 4: Docker & Compose Validation]

    B --> C1[Job 2: Backend Tests & Coverage]
    B --> C2[Job 3: Frontend Build & Verification]

    subgraph Job 1: Static Analysis
        L1[Python: Ruff Linter]
        L2[React: Oxlint Engine]
    end

    subgraph Job 2: Pytest Suite
        T1[Unit Tests]
        T2[Spark Melting & Windowing]
        T3[Kafka Producers & Consumers]
        T4[ML CV & SHAP Attributions]
        T5[FastAPI Endpoints]
        COV[Coverage XML Report]
    end

    subgraph Job 3: Vite SPA
        V1[npm ci]
        V2[Vite Production Rollup]
    end

    subgraph Job 4: Containers
        DC[docker compose config validation]
    end
```

---

## 2. Pipeline Stages

### Stage 1: Code Quality & Linting
- **Ruff**: Ultra-fast Rust-based Python linter checking syntax, PEP 8 conventions, unused imports (`F401`), and variable hygiene across all modules.
- **Oxlint**: High-performance JavaScript/JSX linter validating React syntax, unused hooks, and styling attributes with 0 tolerance for warnings.
- **Fail-Fast**: If linting fails, resource-intensive backend and frontend build steps are cancelled early.

### Stage 2: Backend Test Suite & Coverage
- **Environment**: Python 3.12 + Eclipse Temurin Java 17 (required for the local PySpark JVM daemon).
- **Execution**: `pytest -v --cov --cov-config=.coveragerc --cov-report=term-missing --cov-report=xml:coverage.xml`.
- **Scope**:
  - Ingestion connectors (Ensembl, ClinVar, cBioPortal, GTEx)
  - Bronze-to-Silver promoters and schema casting
  - Gold star-schema builder & analytical views
  - PySpark distributed aggregations (ClinVar skew, GTEx melt)
  - Kafka event bus streaming producer, consumers, and Dead Letter Queue (DLQ)
  - Data Quality checks (reference-build verification, gene key resolution)
  - ML Pipeline training (Stratified 5-Fold CV) & SHAP explainability sidecars
  - FastAPI endpoints (health, analytics, variant search, gene expression, ML survival prediction)
- **Artifacts**: Publishes `backend-coverage-report` as a 7-day downloadable XML artifact for external badge services (e.g. Codecov).

### Stage 3: Frontend Build Verification
- **Environment**: Node.js 20 LTS with NPM lockfile caching.
- **Execution**: `npm ci && npm run build`.
- **Validation**: Compiles the React SPA, verifying zero Rollup bundling errors and validating dynamic component imports.

### Stage 4: Docker Compose & Infrastructure Validation
- **Execution**: `docker compose config --quiet`.
- **Verification**: Validates the syntax, service dependencies, network bridges, volume bindings, and environment overrides across all 7 production services (`postgres`, `kafka`, `api`, `frontend`, `airflow-init`, `airflow-webserver`, `airflow-scheduler`).

---

## 3. Developer Pre-Commit Hooks

Developers can run static checks locally before staging commits using `.pre-commit-config.yaml`:
```bash
pip install pre-commit
pre-commit install
pre-commit run --all-files
```
The hooks enforce:
- No trailing whitespaces
- Correct POSIX end-of-file formatting
- Valid YAML & JSON syntax
- Merge conflict marker detection
- Automatic Ruff formatting and lint fixes

---

## 4. Test Categories & Pytest Configuration

All tests reside under `tests/` and are classified by markers defined in `pytest.ini`:

| Marker | Purpose | Example Test Files |
|---|---|---|
| `unit` | Isolated unit logic (no I/O or JVM) | `test_data_quality.py`, `test_streaming_schemas.py` |
| `integration`| Multi-component integration flows | `test_gold_builder.py`, `test_analytics_views.py` |
| `spark` | Local Spark JVM tests | `test_spark_clinvar_analytics.py`, `test_spark_gtex_melt.py` |
| `streaming` | In-memory Kafka producer / consumer flows | `test_streaming_producer.py`, `test_streaming_dlq.py` |
| `ml` | scikit-learn models & SHAP explainers | `test_ml_pipeline.py`, `test_ml_explainability.py` |
| `api` | FastAPI TestClient HTTP requests | `test_api.py` |
