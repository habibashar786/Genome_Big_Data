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
    Phase 12 Machine Learning         :p12, after p11, 4d
    Phase 13 ML Explainability        :p13, after p12, 2d

    section Product
    Phase 14 API (FastAPI)            :p14, after p13, 3d
    Phase 15 React Frontend           :p15, after p14, 4d
    Phase 16 Docker                   :p16, after p15, 2d
    Phase 17 Testing / CI             :p17, after p16, 3d
    Phase 18 MLOps                    :p18, after p17, 2d

    section Deployment & Positioning
    Phase 19 Cloud Architecture        :p19, after p18, 2d
    Phase 20 Observability             :p20, after p19, 2d
    Phase 21 Security                  :p21, after p20, 1d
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
| 9 | Airflow | Done | 100% | Batch DAG (ingestion -> silver_promotion -> gold_build -> spark_analytics) + streaming demo DAG, TaskFlow API with TaskGroups. **Deviation:** required Java/JAVA_HOME + pytest venv setup; Airflow 3.x API changes (DagBag, timetable) needed test updates. Testing caught and fixed a real bug: redundant TaskGroup>>TaskGroup edge causing a 5x5 ingestion-to-silver fan-out instead of the intended 1:1 pairing. |
| 10 | Data Quality | Done | 100% | Pydantic-based `data_quality/` module (no Great Expectations/Deequ, consistent with project's existing style). Three checks: GRCh38 reference-build consistency (silver + gold), gene_key resolution rate on fact_variant/fact_expression (warn >1%, fail >5%), and silver drop-rate from each source's `_lineage.json` sidecar (warn >10%, fail >25%). Wired into the batch DAG as a `data_quality_gate` task after both Spark analytics tasks; raises on any hard failure. 6 new tests (5 checks + 1 DAG dependency test), 63/63 total passing. |
| 11 | Analytics | Done | 100% | SQL + pandas analytics layer (no new infra — sqlite3 stdlib, no Postgres). 8 views on the gold star schema via `pd.read_sql`, several joining across multiple fact tables for the first time in the project (per-gene variant/mutation/expression rollup, survival-by-mutation-status, tissue expression profile, study cohort summary, chromosome variant density, cross-study driver-gene comparison, clinical attribute coverage, tissue-specificity index/CV). Materialized as Parquet under `data_lake/gold/analytics/`. Wired into the batch DAG as `analytics_views`, running parallel to `data_quality_gate`. 10 new tests (9 view tests + 1 DAG dependency test), 73/73 total passing. |
| 12-24 | (see Gantt above) | Not started | 0% | Planned, not yet executed |

**Remaining work:** 12 of 24 phases not yet started (Phases 12-24). Phase 11 is fully complete; Phase 12 (Machine Learning) is the next phase.
**Phase 9 deviation note:** Required local environment setup not previously needed (Java/JAVA_HOME for PySpark, pytest missing from the .venv, pytest resolving to /usr/bin/pytest instead of the venv copy). DagBag/timetable test assertions needed updating for the Airflow 3.x API (include_examples removed, DagBag.get_dag() requires airflow db migrate, schedule_interval removed from DAG). Testing caught a real bug: a redundant TaskGroup >> TaskGroup edge created a 5x5 fan-out between every ingestion task and every silver_promotion task instead of the intended 1:1 pairing already established via TaskFlow argument-passing; removed the redundant edge.

## How this file gets updated
At the end of every phase: mark it `done` in the Gantt block above, update its row in the status table, and note any deviation from the estimated duration (e.g. "Phase 7 took 6 days, not 4 — skew handling on the ClinVar VCF took longer than planned"). No phase is marked done until its checkpoint has been approved in chat.
