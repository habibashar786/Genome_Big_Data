# GenomeFlow — Repository structure

Every top-level directory and why it exists. Code lands here incrementally, phase by phase — most are still empty and will be explained further (with their own README) as their phase is built.

| Directory | Purpose | Populated in |
|---|---|---|
| `data_ingestion/` | Source connectors (Ensembl, ClinVar, cBioPortal, GTEx) — fetch raw data and write it to bronze with provenance metadata. No cleaning/joining here. | Phase 4 (this phase) |
| `streaming/` | Kafka event schema, producer, and consumers (bronze-writer + pathogenic-flip alerting) for the ClinVar event-driven path. Pure logic (schema validation, skew-free flip detection) is separated from the thin Kafka I/O so it's unit-testable without a broker. | Phase 8 |
| `data_validation/` | Schema and referential-integrity checks that run *before* data is trusted downstream (distinct from `data_quality/`, which runs *after* transformation as a gate). | Phase 4–10 |
| `data_transformation/` | PySpark transformation logic: bronze → silver → gold. | Phase 5, 7 |
| `data_quality/` | The data quality framework: null checks, duplicate checks, invalid coordinate/chromosome checks, drift checks, and the quality report generator. | Phase 10 |
| `data_modeling/` | SQL DDL for the star schema (fact/dim tables), migrations. | Phase 6 |
| `analytics/` | SQL + Spark analytical queries (variant frequency, gene-level stats, etc.) — read-only consumers of the gold layer. | Phase 11 |
| `ml/` | Feature engineering, training, evaluation, SHAP explainability, MLflow tracking. | Phase 12–13 |
| `api/` | FastAPI service — the single contract between the data layer and the frontend. | Phase 14 |
| `frontend/` | React/Next.js dashboard — replaces the original brief's Streamlit choice (Phase 0 decision). Consumes only the FastAPI contract. | Phase 15 |
| `orchestration/dags/` | Airflow DAGs tying ingestion → transformation → quality → analytics → ML together. | Phase 9 |
| `infrastructure/docker/` | Dockerfiles + docker-compose for Postgres, Kafka, Airflow, API, frontend. | Phase 16 |
| `data_lake/{bronze,silver,gold}/` | The actual lakehouse storage on disk (Parquet). Bronze = raw + provenance; Silver = cleaned/conformed (GRCh38, typed); Gold = analytics-ready star schema aggregates. | Phase 4 onward (bronze), 5/7 (silver/gold) |
| `tests/` | pytest unit/integration tests for ingestion, transformation, API, and data quality. | Every phase that ships code |
| `docs/` | Architecture diagrams (`architecture/`), the project scope log, this file, and the 24-phase Gantt tracker (`project_management/`). | Ongoing |

## Why bronze/silver/gold instead of one flat "processed" folder
Each layer answers a different question:
- **Bronze** — "what did the source actually send us?" (audit trail, replayable if silver logic changes)
- **Silver** — "is this clean, typed, and on one reference build?" (GRCh38-conformed, deduplicated)
- **Gold** — "is this ready for a BI tool or a model to consume?" (aggregated, dimensional, fast to query)

This means a bug in the silver transformation logic can be fixed and *replayed from bronze* — you never have to re-download from Ensembl/ClinVar/GTEx/cBioPortal just because a transformation had a bug.
