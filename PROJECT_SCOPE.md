# GenomeFlow — Project Scope Log

Living record of decisions made phase-by-phase. Update this file at the end of every phase; do not let decisions live only in chat history.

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

## Upcoming
- **Phase 9 — Airflow:** orchestrate ingestion → silver → gold → Spark → (optionally) streaming into a real DAG with retries and alerting.
- **Phase 10 — Data Quality:** formalize the data-quality framework (this is also where the symbol-resolution and out-of-scope-row metrics flagged in Phases 5–6 get turned into real checks).
- **Phase 11 — Analytics:** build a BI-dashboard-precursor analytics layer on top of the Phase 6 star schema. Reads gold Parquet via pandas, loads into an in-memory SQLite database, and expresses each analytical result as a real SQL query (joins, aggregates, window functions where relevant) executed via `pd.read_sql` -- no new infra dependency, genuine SQL skill demonstration. Goes beyond Phase 6's five sample queries by producing eight reusable, saved analytical views, each materialized as its own Parquet output under `data_lake/gold/analytics/`: (1) a per-gene cross-fact rollup combining variant, mutation, and expression data -- the first view joining all three fact tables; (2) survival outcomes by mutation status, exercising `dim_subject.os_status`/`os_months`, unused until now; (3) a tissue expression profile with per-tissue summary statistics; (4) a study-level cohort summary (subject counts, mutation events, age, stage distribution); (5) chromosome-level variant density; (6) cross-study driver-gene comparison; (7) clinical attribute coverage from `fact_clinical_observation`'s EAV structure; (8) a tissue-specificity index (coefficient of variation of expression across tissues). Paired with an `analytics/` module (one function per view) and tests. This becomes the concrete data surface both a future BI dashboard (Phase 20+) and Phase 12's ML feature engineering will read from, rather than each building its own ad hoc queries. **Explicitly out of scope:** any dashboard UI itself, and populating `dim_time`/`last_evaluated_date_key` (a pre-existing gap from Phase 6, not Phase 11's responsibility -- flagged for a future phase).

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
