# GenomeFlow — 24-Phase Roadmap & Status

This is a lightweight progress tracker for the project's 24-phase plan — not a formal research-management framework (that applies to a different project). Durations below are **planning estimates**, not measured hours, and are labeled as such; nothing here claims actual elapsed time unless marked "Actual."

## Status legend
`done` = completed and approved | `active` = in progress now | unmarked = planned, not started

```mermaid
gantt
    title GenomeFlow — 24 Phase Roadmap (estimated planning schedule)
    dateFormat  YYYY-MM-DD
    axisFormat  %b %d
    todayMarker on

    section Foundation
    Phase 0 Project Definition        :done, p0, 2026-09-01, 1d
    Phase 1 Dataset Discovery         :done, p1, after p0, 2d
    Phase 2 Genomics Domain           :done, p2, after p1, 2d
    Phase 3 System Architecture       :done, p3, after p2, 3d

    section Data Engineering
    Phase 4 Data Engineering Setup    :done, p4, after p3, 3d
    Phase 5 Data Lake (Bronze/Silver/Gold) :done, p5, after p4, 3d
    Phase 6 SQL & Data Modeling       :done, p6, after p5, 3d

    section Processing
    Phase 7 Apache Spark              :done, p7, after p6, 4d
    Phase 8 Apache Kafka              :done, p8, after p7, 3d
    Phase 9 Airflow Orchestration     :done, p9, after p8, 3d
    Phase 10 Data Quality             :done, p10, after p9, 2d

    section Analytics & ML
    Phase 11 Analytics                :done, p11, after p10, 3d
    Phase 12 Machine Learning         :done, p12, after p11, 4d
    Phase 13 ML Explainability        :done, p13, after p12, 2d

    section Product
    Phase 14 API (FastAPI)            :done, p14, after p13, 3d

    Phase 15 React Frontend           :done, p15, after p14, 4d
    Phase 16 Docker                   :done, p16, after p15, 2d
    Phase 17 Testing / CI             :done, p17, after p16, 3d
    Phase 18 MLOps                    :done, p18, after p17, 2d

    section Deployment & Positioning
    Phase 19 Cloud Architecture        :done, p19, after p18, 2d
    Phase 20 Observability             :done, p20, after p19, 2d
    Phase 21 Security                  :done, p21, after p20, 1d
    Phase 22 GitHub Repository         :p22, after p21, 2d
    Phase 23 Recruiter Positioning     :p23, after p22, 2d
    Phase 24 Recruiter Scorecard       :p24, after p23, 1d
```

## Status table

| Phase | Name | Status | % Complete | Notes |
|---|---|---|---|---|
| 0 | Project Definition | Done | 100% | React-over-Streamlit decision, volume strategy, non-negotiable rules locked |
| 1 | Dataset Discovery | Done | 100% | GTEx primary; ClinVar, cBioPortal/TCGA, Ensembl enrichment; 1000 Genomes optional |
| 2 | Genomics Domain Understanding | Done | 100% | GRCh38 standardized, gene-level grain, FASTQ/BAM explicitly out of scope |
| 3 | System Architecture | Done | 100% | 10 Mermaid diagrams + decision table delivered in `docs/architecture/ARCHITECTURE.md` |
| 4 | Data Engineering | Done | 100% | All 4 source connectors built and unit-tested: Ensembl (dim_gene), ClinVar (variant significance), cBioPortal (clinical + driver-gene mutations), GTEx (expression matrix, dual-mode). |
| 5 | Data Lake | Done | 100% | Silver promotion implemented for all 4 sources (schema validation, type casting, dedup, partitioning, lineage sidecar). **Deviation:** Gold layer deferred to Phase 6 by design, since gold's star-schema shape depends on Phase 6's dimensional model — documented in `docs/architecture/data_lake_design.md`. |
| 6 | SQL & Data Modeling | Done | 100% | Star schema DDL (`data_modeling/schema.sql`), ER + star diagrams, sample queries, and `gold_builder.py` populating gold as Parquet (Postgres load optional via DATABASE_URL, since Postgres isn't containerized until Phase 16). |
| 7 | Apache Spark | Done | 100% | ClinVar row-heavy skew/window/broadcast job + GTEx wide-matrix RDD-flatMap melt, both validated against real PySpark (5/5 tests passing). Honest pandas-vs-Spark benchmark script provided (no fabricated numbers). |
| 8 | Apache Kafka | Done | 100% | Event schema + producer (with demo corruption injection) + 2 independent consumer groups (bronze-writer, pathogenic-flip alerting) + DLQ, all pure logic validated offline (19/19 tests, kafka-python not even installed). Early single-broker docker-compose for testing before Phase 16. |
| 9 | Airflow | Done | 100% | Batch DAG (ingestion -> silver_promotion -> gold_build -> spark_analytics) + streaming demo DAG, TaskFlow API with TaskGroups. |
| 10 | Data Quality | Done | 100% | Pydantic-based `data_quality/` module. Three checks: GRCh38 reference-build consistency, gene_key resolution rate (>95%), and silver drop-rate. Wired into batch DAG as `data_quality_gate`. |
| 11 | Analytics | Done | 100% | SQL + pandas analytics layer (8 views on gold star schema via `pd.read_sql`). Materialized as Parquet under `data_lake/gold/analytics/`. Wired into batch DAG as `analytics_views`. |
| 12 | Machine Learning | Done | 100% | Multi-omic feature engineering, 5-fold Stratified K-Fold CV, RandomForest model training pipeline, evaluation reports, model artifact serialization (`survival_classifier.joblib` and `_model_metadata.json`), wired into Airflow DAG as `ml_pipeline`. 6 new unit tests (82/82 total passing). |
| 13 | ML Explainability | Done | 100% | SHAP (SHapley Additive exPlanations) value calculation engine (`shap.TreeExplainer`), global & local feature attributions, JSON sidecar (`shap_summary.json`), wired step 4 into `run_ml_pipeline`. 2 new unit tests (84/84 total passing). |
| 14 | API (FastAPI) | Done | 100% | FastAPI REST API (`api/main.py`), CORS middleware, OpenAPI `/docs`, routers (`health`, `analytics`, `variants`, `expression`, `predict`), Pydantic schemas. 9 new unit tests (93/93 total passing). |
| 15 | React Frontend (Vite + React) | Done | 100% | Full SPA dashboard: Overview (stats + charts), Variant Explorer (search/filter/sort table), Gene Expression (tissue TPM bars + compare mode), ML Prediction (interactive form + risk gauge + radar + attributions), Pipeline Status (Airflow task list + architecture), About (roadmap). recharts, react-router-dom. Build: 2473 modules, exit 0. |
| 16 | Docker & docker-compose | Done | 100% | Multi-stage Dockerfile for FastAPI (slim-bookworm, non-root user, healthcheck), multi-stage Dockerfile.frontend (Node build -> nginx alpine), docker/nginx.conf (SPA routing & API proxy), docker/postgres-init.sh (multi-DB setup), .dockerignore, docker-compose.yml orchestrating 7 services (postgres, kafka, api, frontend, airflow-init/webserver/scheduler). Validated via `docker compose config`. |
| 17 | Testing / CI | Done | 100% | GitHub Actions workflow (`.github/workflows/ci.yml`) with 4 jobs: Ruff + Oxlint linting, Pytest + Spark + Coverage XML, Frontend build, Docker compose validation. Pre-commit hooks (`.pre-commit-config.yaml`), `pytest.ini` with custom markers and warning filters, `.coveragerc`. CI/CD architecture doc (`docs/architecture/ci_cd_design.md`). |
| 18 | MLOps & Experiment Tracking | Done | 100% | MLflow experiment tracking integration (`ml/model_trainer.py`, `ml/run_pipeline.py`), parameter/metric/tag/artifact logging, model loadability verification, offline fallback, MLflow container in `docker-compose.yml`, design doc `docs/architecture/mlops_design.md`. 3 new unit tests (96/96 total passing). |
| 19 | Cloud Architecture & IaC | Done | 100% | AWS target architecture and validated safe Terraform foundation added (`infrastructure/terraform/`); no AWS account resources have been provisioned. |
| 20 | Observability | Done | 100% | JSON API logs, request IDs, failure-path metrics, Prometheus scraping, three alert rules, Alertmanager, and a provisioned three-panel Grafana dashboard. Runtime-verified on 2026-10-15 with all HTTP checks returning 200 and the Prometheus API target `up`. |
| 21 | Security | Done | 100% | API/browser hardening, localhost-only published ports, private database network, dependency upgrades, container controls, secrets template, and CI security gates. Runtime-verified 2026-10-15. |
| 22-24 | (see Gantt above) | Not started | 0% | Planned, not yet executed |

## Governed Extension Track — additive to the 24-phase core

This track implements the approved ML/XAI, grounded-knowledge, and
drug-discovery research extension without renumbering or replacing the core
roadmap. Every increment requires a machine-readable evidence packet and
independent quality/safety approval before dashboard presentation.

| Increment | Scope | Status | Required acceptance gates |
|---|---|---|---|
| E1 | Evidence and artifact contracts | Active | Persisted evaluation/XAI artifacts, allow-listed repository citations, SHA-256 evidence manifest, gold-source/lineage labels, source registry, live GRCh38/gene-resolution/drop-rate checks, and an auditable gene-resolution review policy are implemented; verified publisher terms, release identifiers, approved cross-reference mappings, and full lineage coverage remain. |
| E2 | Chemistry and assay normalization | Planned | Compound identity/unit validation, traceable structure image/source |
| E3 | Model evaluation and MLOps comparison | Active | Persisted OOF artifact, ROC/PR/calibration, TP/TN/FP/FN, and two-model comparison are implemented; reproducibility and promotion gates remain. |
| E4 | SHAP/LIME and evidence graph | Active | Live deterministic SHAP TreeExplainer and LIME local-surrogate responses, with method/status/seed/limitations and stored LIME background; run linkage and fidelity review remain. |
| E5 | Constrained generative design | Planned | Validity, constraint, duplicate, uncertainty, and human-review gates |
| E6 | Evidence cockpit and independent audit | Planned | API/UI provenance agreement, regression/rollback, safety/quality approval |

**Extension rule:** correlation, attribution, similarity, docking, or generated
content cannot be presented as causal, diagnostic, therapeutic, efficacy, or
safety evidence. The frontend must distinguish measured evidence, prediction,
and hypothesis states.

**Remaining work:** 3 core phases remain (Phases 22-24). Phase 19 is complete as a design/IaC artifact; no AWS deployment is claimed. Phases 20 and 21 are complete and locally runtime-verified. Extension E1 and E3 are active in parallel, with E3's first dashboard/API artifact delivered.

## Version 2 product evolution

The controlled plan for evolving GenomeFlow into a genomic target-discovery
evidence cockpit is defined in `release_v2_action_plan.md`. This work is
additive to the original phases and uses sequential V2.0–V2.6 evidence gates.
Planning is complete and V2.0 Baseline lock closed on 2026-10-18. Its evidence
packet is recorded in `v2_0_gate_evidence.md`. V2.1 evidence-safe UX foundation
is active behind feature flags; external release approval remains deferred to
V2.6.



**Phase 9 deviation note:** Required local environment setup not previously needed (Java/JAVA_HOME for PySpark, pytest missing from the .venv, pytest resolving to /usr/bin/pytest instead of the venv copy). DagBag/timetable test assertions needed updating for the Airflow 3.x API (include_examples removed, DagBag.get_dag() requires airflow db migrate, schedule_interval removed from DAG). Testing caught a real bug: a redundant TaskGroup >> TaskGroup edge created a 5x5 fan-out between every ingestion task and every silver_promotion task instead of the intended 1:1 pairing already established via TaskFlow argument-passing; removed the redundant edge.

## How this file gets updated

### Local-first completion control — 2026-10-21

`local_first_completion_plan.md` organizes remaining core phases, V2 and research
extensions into L01–L14 (complete local implementation/acceptance) followed by
C01–C02 (lowest-cost suitable cloud selection and authorized public release).
Begin with L01 scope/repository reconciliation and L02 updated local Compose
integration. Existing phase status does not mean the current complete release
has passed integrated local acceptance. No cloud deployment is claimed.
At the end of every phase: mark it `done` in the Gantt block above, update its row in the status table, and note any deviation from the estimated duration (e.g. "Phase 7 took 6 days, not 4 — skew handling on the ClinVar VCF took longer than planned"). No phase is marked done until its checkpoint has been approved in chat.
