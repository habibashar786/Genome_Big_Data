# GenomeFlow — Project Scope Log

Living record of decisions made phase-by-phase. Update this file at the end of every phase; do not let decisions live only in chat history.

## Release direction — local first (2026-10-21)

User direction: complete the agreed platform/research scope, deploy and verify
the whole project locally, and only then select the cheapest suitable cloud for
public release. The controlling completion/orchestration plan is
`docs/project_management/local_first_completion_plan.md` (L01–L14, C01–C02).
The existing AWS design is a reference, not a deployment/provider commitment.
No cloud price, purchase, public deployment or full local acceptance is claimed.

This policy coordinates the original core phases, V2.0–V2.6 and E1–E6 without
silently dropping chemistry or generative-research scope. Start by reconciling
the requirement ledger, then integrate the current UI/API into local Compose.
Only a complete local acceptance packet permits cloud selection/public release
planning to advance. Source recovery alone is not runtime rollback readiness.

Local integration checkpoint (2026-10-21): the latest frontend/API now run in
Compose on localhost:3000/8000. Requirement inventory and deployment evidence
are recorded in `docs/project_management/local_compose_integration.md`. This is
engineering integration, not full local acceptance or V2.1 gate closure.

## Phase 0 — Project Definition (approved)
- **Title:** GenomeFlow — End-to-End Big Data Engineering and Genomic Analytics Platform
- **Positioning:** production-style portfolio project for Senior Data Engineer / Big Data Engineer / Data Scientist / ML Engineer / healthcare analytics / digital transformation roles
- **Frontend decision:** React (Next.js) + Recharts/react-plotly.js — replaces Streamlit from the original brief. FastAPI is the single contract between backend and frontend.
- **Volume strategy:** dev tier (1–5GB) for iteration; "scale demo" tier (20–100GB) to genuinely justify Spark; 1TB+ story documented as architectural projection only, never claimed as executed.
- **Non-negotiable rules carried through every phase:** no fabricated stats/performance numbers, no claimed cloud deployment unless actually run, no biological causation claims from ML correlation, public/synthetic data only.

## Phase 1 — Dataset Discovery (approved)
- **Primary dataset:** GTEx v8 public bulk RNA-seq gene expression (TPM matrices). Public, no DUA/login required (protected genotype/WGS data is explicitly out of scope).
- **Enrichment datasets:**
  1. ClinVar — variant clinical-significance VCF/tab-delimited; also doubles as the realistic Kafka "new submission" event source (weekly release cadence).
  2. cBioPortal / TCGA (2–3 selected cancer studies) — public REST API, supplies clinical + mutation + expression context and the supervised ML phenotype/outcome label.
  3. Ensembl — gene/chromosome reference dimension source.
  4. *(Optional, time-permitting)* 1000 Genomes Phase 3 — 2–3 chromosomes only, population allele-frequency enrichment.
- **Explicitly rejected as primary:** 1000 Genomes alone (no phenotype/disease label; population-only prediction raises ethical framing issues better avoided as a headline ML task).
- Status: locked in; revisit only if Phase 7–12 analysis surfaces a real problem with the selection.

## Phase 2 — Genomics Domain Understanding (approved)
- **Reference build standardized on GRCh38** across all sources — GRCh37/38 mismatch flagged as the most common real-world genomics join bug, and checked explicitly in the data quality framework (Phase 10).
- **Expression grain: gene-level**, not transcript-level (documented as a future extension, not an oversight).
- **Explicit scope boundary:** pipeline starts at analysis-ready data (called variants, quantified expression) — no FASTQ/BAM raw-sequencing processing. Stated in README Limitations, not hidden.
- Concept → artifact map (gene→dim_gene, variant→fact_variant, expression→fact_expression, phenotype→ML label, etc.) — see chat log for full table; will be formalized as DDL in Phase 6.

## Phase 3 — System Architecture (delivered — see `docs/architecture/ARCHITECTURE.md`)
- 10 Mermaid diagrams: high-level, detailed, data flow, ETL flow (GTEx worked example), Kafka flow (ClinVar events), Airflow DAG, data lake (bronze/silver/gold), ML pipeline, API architecture, AWS cloud architecture (documented only, not deployed).
- Key decisions locked: lakehouse pattern over flat warehouse, Kafka scoped to ClinVar only (not decorative), Airflow over cron, React/Next.js consistently reflected across every relevant diagram, AWS as the single documented cloud target.
- Progress tracking: a 24-phase Gantt chart now lives at `docs/project_management/roadmap_gantt.md` (Mermaid `gantt` block + status table), updated at the end of every phase.

## Phase 4 — Data Engineering (delivered)
- 4 source connectors built and unit-tested: `data_ingestion/ensembl_ingestor.py` (dim_gene), `data_ingestion/clinvar_ingestor.py` (variant clinical significance, GRCh38-filtered, chunked streaming), `data_ingestion/cbioportal_ingestor.py` (clinical + driver-gene-panel mutations across 3 TCGA Pan-Cancer Atlas studies), `data_ingestion/gtex_ingestor.py` (expression matrix, dual-mode: median-by-tissue for dev, full-per-sample documented as the Spark-scale option).
- Shared `data_ingestion/base.py` contract: fetch → validate non-empty → write bronze Parquet + `_metadata.json` provenance sidecar.
- All connectors covered by offline unit tests (mocked HTTP) in `tests/`.
- `docs/repository_structure.md` explains every top-level directory.

## Phase 5 — Data Lake (delivered)
- Silver promotion implemented for all 4 sources via `data_transformation/base_promoter.py` (shared contract) + `data_transformation/silver_promoters.py` (5 concrete promoters, cBioPortal has 2).
- Each promotion: schema validation → type casting/coordinate validation → dedup → partitioned Parquet write → `_lineage.json` sidecar (bronze source, rows in/out, duplicates dropped).
- Full design rationale, partitioning choices, versioning/lineage approach, and the 1GB→100GB→1TB+ scaling narrative: `docs/architecture/data_lake_design.md`.
- **Documented deviation:** Gold layer intentionally deferred to Phase 6 (its shape depends on Phase 6's star schema) rather than built twice.
- **Documented simplification:** ingestion is full-refresh, not incremental; a real incremental design is flagged as a natural Phase 8 (Kafka) extension.

## Phase 6 — SQL & Data Modeling (delivered)
- Star schema DDL: `data_modeling/schema.sql` (dim_chromosome, dim_gene, dim_tissue, dim_study, dim_subject, dim_time; fact_variant, fact_expression, fact_mutation, fact_clinical_observation). SCD Type 1, surrogate keys, symbol-based gene linkage documented as a known limitation.
- ER diagram + star schema diagram + full rationale: `docs/architecture/data_model.md`.
- Sample analytical queries (pathogenic burden, top-expressed genes, mutation frequency, cross-source join, gene-resolution data-quality check): `data_modeling/sample_queries.sql`.
- Gold layer populated via `data_transformation/gold_builder.py` — writes gold as Parquet (Postgres load optional via `DATABASE_URL`, since Postgres isn't containerized until Phase 16).

## Phase 7 — Apache Spark (delivered)
- `data_transformation/spark_session.py`: shared local[*] SparkSession factory, tuned shuffle partitions (8, not the 200 default) for laptop-scale runs.
- `data_transformation/spark_clinvar_analytics.py`: row-heavy ClinVar workload — real biological skew (TP53/BRCA1/BRCA2/MSH2/MLH1 over-represented), skew profiling before salting, naive-vs-salted totals asserted equal, window function (rank genes within chromosome), broadcast join against dim_gene, caching.
- `data_transformation/spark_gtex_melt.py`: wide-matrix (56.2k x ~17.4k) melt via RDD `flatMap` instead of DataFrame melt/stack — documented Catalyst-overhead reason; hash-bucketed output partitioning (not raw gene ID, to avoid the small-files problem).
- `data_transformation/benchmark_pandas_vs_spark.py`: honest, unfilled-in-advance pandas-vs-Spark timing script — no fabricated numbers.
- `docs/spark_setup.md`: Windows-specific PySpark setup (Java, winutils.exe, HADOOP_HOME, PYSPARK_PYTHON).
- `docs/architecture/spark_design.md`: full rationale + benchmark results table (to be filled in by running the script locally).
- All Spark logic (aggregation, skew salting, window function, RDD melt) validated against a real local PySpark session before being written here — 5/5 tests passing.

## Phase 8 — Apache Kafka (delivered)
- `streaming/schemas.py`: JSON event envelope with explicit `schema_version` (documented simplification vs. a full Confluent Schema Registry — justified given one producer/two consumers all live in this repo).
- `streaming/producer.py`: replays ClinVar silver rows as events; `--corruption-rate` demo flag proves the DLQ path end-to-end rather than shipping untested error handling.
- `streaming/consumer_bronze_writer.py`: independent consumer group writing batched valid events as a streaming bronze increment — the concrete answer to Phase 5's flagged "incremental ingestion" gap.
- `streaming/consumer_pathogenic_alert.py`: independent consumer group detecting clinical-significance flips to/from "Pathogenic", with a local JSON state store (documented simplification vs. a KTable/Redis in production).
- `streaming/dlq.py`: shared dead-letter-queue helper.
- `infrastructure/docker/kafka-dev-single-broker.docker-compose.yml`: minimal early Kafka for testing this phase now, ahead of Phase 16's full containerization.
- All pure logic (schema validation, corruption injection, valid/invalid splitting, flip detection) unit-tested offline — 19/19 passing, verified with kafka-python not even installed, proving real decoupling from the broker.

## Phase 9 — Airflow Orchestration (delivered)
- Orchestrated ingestion -> silver -> gold -> Spark analytics -> DQ gate -> Analytics views -> ML pipeline into `orchestration/dags/genomeflow_batch_pipeline.py`.
- TaskFlow API (@dag, @task), TaskGroups, retries with backoff, manual trigger timetable.

## Phase 10 — Data Quality Framework (delivered)
- Pydantic-based `data_quality/` module (`models.py`, `checks.py`, `run_checks.py`) enforcing GRCh38 build consistency, gene key resolution rates (>95%), and silver drop-rate thresholds. Wired into Airflow DAG.

## Phase 11 — Analytics & SQL Layer (delivered)
- SQL + pandas analytics engine in `analytics/views.py` building 8 cross-fact analytical views stored as Gold Parquet files under `data_lake/gold/analytics/`.

## Phase 12 — Machine Learning Pipeline (delivered)
- `ml/config.py`: ML pipeline settings, random seeds, driver gene panel selection, non-causation disclaimer.
- `ml/feature_engineering.py`: Multi-omic feature extraction matrix $X$ (age, somatic mutation burden, driver gene mutation flags, TPM expression values) and binary target $y$ (`target_deceased`).
- `ml/model_trainer.py`: Stratified 5-Fold Cross Validation, model pipeline building (`StandardScaler` + `RandomForestClassifier`), feature importances, and serialization (`survival_classifier.joblib` and `_model_metadata.json` sidecar).
- `ml/evaluate.py`: Evaluation metrics reporting (ROC-AUC, F1 score, confusion matrix, precision/recall).
- `ml/run_pipeline.py`: End-to-end CLI orchestrator script.
- Airflow integration: Wired as `ml_pipeline` task in `orchestration/dags/genomeflow_batch_pipeline.py`.
- Documentation: `docs/architecture/ml_pipeline_design.md`.
- Tests: 6 new unit & integration tests in `tests/test_ml_pipeline.py` (82/82 total tests passing).

## Phase 13 — ML Explainability & Interpretability (delivered)
- `ml/explainability.py`: SHAP (SHapley Additive exPlanations) value calculation engine using `shap.TreeExplainer`.
- Global & Local Feature Attribution: Calculates mean absolute SHAP values per feature and sample-level risk contribution profiles.
- Artifact sidecar: Exports `data_lake/gold/ml_models/shap_summary.json` with non-causation disclaimer.
- ML pipeline integration: Wired step 4 into `ml/run_pipeline.py`.
- Documentation: `docs/architecture/ml_explainability_design.md`.
- Tests: 2 new unit & integration tests in `tests/test_ml_explainability.py` (84/84 total tests passing).

## Phase 14 — FastAPI Backend REST API (delivered)
- `api/main.py`: FastAPI application entry point with CORS middleware, OpenAPI docs (`/docs`), and router registration.
- `api/config.py`: APISettings configuration for paths, prefixes, and CORS rules.
- `api/schemas.py`: Pydantic request & response schemas (`HealthResponse`, `AnalyticsViewsListResponse`, `VariantSearchResponse`, `TissueExpressionResponse`, `SurvivalPredictionResponse`).
- `api/dependencies.py`: Data lake Parquet loaders and in-memory model cache.
- Routers: `health.py`, `analytics.py`, `variants.py`, `expression.py`, `predict.py`.
- Documentation: `docs/architecture/api_design.md`.
- Tests: 9 new unit & integration tests in `tests/test_api.py` (93/93 total tests passing).

## Phase 15 — React Frontend Dashboard (delivered)
- `frontend/src/`: Vite + React 19 single-page dashboard with responsive sidebar navigation and dark theme.
- Pages: Overview (summary KPIs, pathogenicity charts), Variant Explorer (searchable, filterable ClinVar table), Expression (tissue TPM comparisons), ML Prediction (multi-omic risk scoring with radar profile and attributions), Pipeline (Airflow task DAG and architecture), About.
- Verification: Oxlint (0 warnings, 0 errors), Vite production build (2473 modules compiled).

## Phase 16 — Docker & Containerization (delivered)
- `Dockerfile`: Multi-stage FastAPI backend container with slim runtime, non-root user, and healthcheck.
- `Dockerfile.frontend`: Multi-stage Node builder and Nginx 1.27 Alpine runtime with SPA history fallback.
- `docker/nginx.conf`: Static asset caching and `/api/` reverse-proxy routing.
- `docker/postgres-init.sh`: Multi-database setup (`genomeflow` + `airflow`).
- `docker-compose.yml`: Production composition orchestrating 7 services (`postgres`, `kafka`, `api`, `frontend`, `airflow-init`, `airflow-webserver`, `airflow-scheduler`). Validated via `docker compose config`.

## Phase 17 — Testing & CI/CD Pipeline (delivered)
- `.github/workflows/ci.yml`: Multi-stage GitHub Actions CI workflow (Ruff + Oxlint linting, Pytest + PySpark + coverage XML artifact, Frontend Vite build, Docker compose validation).
- `.pre-commit-config.yaml`: Git pre-commit hooks for whitespace, EOF, YAML/JSON validation, and Ruff formatting.
- `pytest.ini`: Custom test categorization markers and warning filters.
- `.coveragerc`: Source inclusion, test omission, and branch coverage configuration.
- `docs/architecture/ci_cd_design.md`: CI/CD architecture and pipeline documentation.

## Phase 18 — MLOps & Experiment Tracking (delivered)
- `ml/config.py`: Added MLOps settings (`mlflow_tracking_uri`, `mlflow_experiment_name`, `mlflow_enabled`).
- `ml/model_trainer.py`: Added `log_mlflow_run()` logging hyperparameters, cross-validation metrics, feature importances, Scikit-learn model artifact with `skops_trusted_types` tree security, JSON metadata sidecar, and SHAP summary.
- `ml/run_pipeline.py`: Wired Step 5 to record runs to MLflow upon training completion.
- `docker-compose.yml`: Added `mlflow` tracking server container (port 5000) backed by PostgreSQL and persistent `mlflow_data` volume.
- Offline Resilience: Implemented graceful fallback when remote tracking server is offline or unreachable.
- Documentation: `docs/architecture/mlops_design.md`.
- Tests: 3 new unit & integration tests in `tests/test_mlops.py` (96/96 total tests passing).

## Phase 20 — Observability (delivered)

- Structured JSON API request and failure logs with correlation IDs.
- Prometheus-compatible request and cumulative-duration metrics at `/metrics`.
- Docker Compose services for Prometheus, Alertmanager, and Grafana.
- Executable API-down, sustained-5xx, and demo latency alert rules.
- Provisioned `GenomeFlow API Operations` Grafana dashboard.
- Runtime-verified locally on 2026-10-15 across the full container stack; this
  is not a claim of cloud deployment or production paging/SLO operation.

## Phase 21 — Security (delivered)

- Hardened API CORS, trusted-host validation, request IDs, and browser headers.
- Bound all published development services to localhost and kept PostgreSQL on
  the private Compose network; applied container `no-new-privileges` controls.
- Upgraded Airflow to 3.3.2 and MLflow to 3.17.1 with constrained dependency
  installation and a dedicated Airflow DAG processor.
- Added Bandit, pip-audit, npm audit, Trivy, and dependency-review CI gates.
- Runtime-verified the hardened stack and both Airflow DAG imports on
  2026-10-15. Production deployment gates are documented in
  `docs/architecture/security_design.md`.

## Revision 1 — Program Continuity & Additive Extension Policy (approved direction)

The 24-phase GenomeFlow data/ML platform remains the baseline. New capability
is added as governed layers that consume existing versioned data, model, API,
and UI contracts; it must not silently rewrite or invalidate completed phases.
`PROJECT_SCOPE.md` is the durable project-memory index, the roadmap records
delivery status, and the ML/XAI acceptance standard is the quality policy.
Chat context is not a system of record: work resumes by reading these files and
the relevant run/artifact metadata.

### Extension objective and hard boundaries

- Add non-clinical AI-enabled drug-discovery research support that joins genomic
  analytics, MLOps/XAI, chemistry evidence, and a grounded knowledge layer.
- Outputs are hypothesis and prioritization support only. They are not clinical
  diagnosis, treatment selection, dosing, safety determination, proof of
  efficacy, proof of binding, or proof that a molecular change causes an outcome.
- Correlation, SHAP/LIME attribution, docking, similarity, property prediction,
  or generated text never establishes biological or chemical causation. Causal
  claims require explicit study design plus independent external experimental
  evidence, and otherwise remain labelled association or hypothesis.
- GenomeFlow uses public/synthetic data. No patient data, wet-lab execution, or
  autonomous real-world research decision is in scope; qualified human review
  is required before external research use.

### Governed extension layers

1. **Evidence/data contracts:** public or licensed chemistry/bioactivity inputs
   with source, license, version, retrieval date, units, assay/target context,
   schema validation, lineage, and rollback/deprecation notes.
2. **MLOps/evaluation:** immutable run, dataset, feature, split, seed,
   threshold, environment, and artifact-hash metadata; out-of-fold ROC/PR,
   calibration, TP/TN/FP/FN, candidate comparison, and promotion gates.
3. **XAI/causality guardrails:** SHAP global/local plus deterministic LIME local
   explanations tied to the same model/run, with method status, stability checks,
   assumptions, and correlation-only framing.
4. **Evidence graph:** variant/gene/pathway/target/compound/assay/outcome links
   labelled `observed_association`, `literature_supported_mechanism`,
   `in_silico_prediction`, or `hypothesis`, including citations, confidence,
   and contradictory evidence.
5. **Generative-design research:** constrained, logged candidate generation with
   model/seed/prompt/template/property constraints. Candidates are marked
   `generated_hypothesis`, deduplicated, validity/scoring checked, and routed
   to human scientific review; no unsupported novelty, synthesizability,
   safety, efficacy, or therapeutic-action claims.
6. **Audience evidence experience:** frontend views show source links, measured
   versus predicted status, run ID, artifact timestamp, confidence/uncertainty,
   assumptions, citations, quality-gate state, and unavailable/failed states.
   Placeholder or mock results must never look like evidence.

### Connected multi-agent operating model

`Contract steward -> data/provenance -> bio/chem evidence curator -> modeling/MLOps -> XAI/evaluation -> GenAI safety/constraint -> API/UI evidence presenter -> independent QA/red-team -> human scientific/product approver`

Each role produces a machine-readable evidence packet with artifact references,
tests, limitations, owner/reviewer decision, and date. Downstream work cannot
promote an incomplete or failed packet. Independent QA can block a release.
The continuous loop is:

`detect drift or gap -> additive change request -> impact/risk review -> implement -> automated validation -> independent QA -> human approval -> release/monitor -> retrospective -> scope-log update`

This is a coordination design, not a claim of autonomous scientific judgement.

### Governed Extension Track (parallel to the original 24 phases)

| Increment | Deliverable | Required gate |
|---|---|---|
| E1 | Evidence and artifact contracts | Provenance, license, schema, lineage |
| E2 | Chemistry/assay normalization and visual provenance | Unit/identity validation; measured vs predicted labels |
| E3 | Research models and MLOps evaluation | Reproducibility, OOF metrics, calibration, comparison |
| E4 | SHAP/LIME plus evidence graph | Fidelity/status and causality-claim review |
| E5 | Constrained generative design and review queue | Validity/constraint checks and human review |
| E6 | API/UI evidence cockpit and independent audit | End-to-end provenance, regression, rollback, safety review |

No extension increment starts before its predecessor evidence packet passes.
The existing `docs/project_management/ml_xai_product_acceptance.md` remains
mandatory for ML/XAI and frontend claims.

## Upcoming

**Roadmap synchronization note (2026-10-10):** The historical list below is
superseded by `docs/project_management/roadmap_gantt.md`. Phase 19 is complete
as a design/IaC artifact, Phase 20 is active, and the Governed Extension Track
above is the approved additive plan for ML/XAI, knowledge, and drug-discovery
research work.
- **Phase 19 — Cloud Architecture & IaC:** AWS/GCP architecture design document, Terraform module stubs for S3/GCS data lake, RDS/Cloud SQL, EMR/Dataproc, and ECS/Cloud Run.




## Repository skeleton (created, empty — code lands here starting Phase 4)
```
Genome_Big_Data/
├── data_ingestion/
├── data_validation/
├── data_transformation/
├── data_quality/
├── data_modeling/
├── analytics/
├── ml/
├── api/
├── frontend/            # React/Next.js (replaces Streamlit)
├── orchestration/
│   └── dags/
├── infrastructure/
│   └── docker/
├── data_lake/
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── tests/
└── docs/
```
