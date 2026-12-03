# GenomeFlow

An end-to-end big data engineering platform for genomic analytics, built on public data.

GenomeFlow ingests four public genomics sources, conforms them to one reference build, models them as a star schema, processes them with Spark, streams variant updates through Kafka, orchestrates everything with Airflow, and gates the output with automated data-quality checks.

> Why this project exists: genomic data arrives in different formats, from different APIs, on different reference builds. Joining it without silent errors is a real data engineering problem. This repo shows how I design for that: layered storage, explicit contracts, replayable pipelines, and tests that run on real data.

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        E[Ensembl<br/>genes]
        C[ClinVar<br/>variants]
        B[cBioPortal / TCGA<br/>clinical + mutations]
        G[GTEx v8<br/>RNA-seq expression]
    end

    Sources --> ING[Ingestion<br/>connectors]
    ING --> BR[(Bronze<br/>raw + provenance)]
    BR --> SI[(Silver<br/>typed, deduped, GRCh38)]
    SI --> GO[(Gold<br/>star schema)]

    SI -. ClinVar rows replayed as events .-> K{{Kafka}}
    K --> KB[Bronze-writer consumer]
    K --> KA[Pathogenic-flip alerts]
    K --> DLQ[Dead-letter queue]

    SI --> SP[Spark jobs<br/>skew salting, RDD melt]
    SP --> GO
    GO --> AN[Analytics views<br/>8 SQL views]
    GO --> DQ[Data-quality gate]

    AF[[Airflow DAGs]] -. orchestrates .-> ING
    AF -.-> SI
    AF -.-> GO
    AF -.-> DQ
```

Full diagrams (data flow, ETL, Kafka, Airflow DAG, data lake) are in [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md).

---

## What is built

| Area | What it does | Where |
|---|---|---|
| Ingestion | Four connectors (Ensembl, ClinVar, cBioPortal, GTEx) sharing one contract: fetch, validate non-empty, write bronze Parquet with a provenance sidecar | [`data_ingestion/`](data_ingestion) |
| Data lake | Bronze → silver promotion with schema validation, type casting, dedup, partitioning, and a lineage file per source | [`data_transformation/`](data_transformation) |
| Modeling | Star schema (6 dimensions, 4 facts), sample analytical queries, gold builder | [`data_modeling/`](data_modeling) |
| Spark | ClinVar job with skew profiling and salting, window functions, broadcast joins; GTEx wide-matrix melt via RDD `flatMap` | [`data_transformation/`](data_transformation) |
| Streaming | Kafka producer, two independent consumer groups, dead-letter queue, versioned event schema | [`streaming/`](streaming) |
| Orchestration | Airflow 3 DAGs (TaskFlow API, TaskGroups): batch pipeline and a streaming demo | [`orchestration/dags/`](orchestration/dags) |
| Data quality | Reference-build consistency, gene-key resolution rate, silver drop-rate; warn/fail thresholds wired into the DAG as a gate | [`data_quality/`](data_quality) |
| Analytics | Eight reusable SQL views over the gold layer, materialized as Parquet | [`analytics/`](analytics) |
| Tests | 18 test files covering ingestion, transforms, Spark, Kafka logic, DAG structure, and quality checks | [`tests/`](tests) |

### Data sources (all public, no restricted data)

| Source | Role |
|---|---|
| GTEx v8 bulk RNA-seq | Primary dataset: gene expression by tissue |
| ClinVar | Variant clinical significance; also the event source for Kafka |
| cBioPortal / TCGA (3 Pan-Cancer Atlas studies) | Clinical outcomes and driver-gene mutations |
| Ensembl | Gene and chromosome reference dimension |

---

## Design decisions worth knowing

- Bronze / silver / gold layers. A bug in silver logic is fixed and replayed from bronze; nothing is re-downloaded.
- One reference build (GRCh38). A GRCh37/38 mismatch is the classic silent genomics join bug, so it is checked explicitly in the quality gate.
- Kafka is scoped to ClinVar only. It is used where an event stream is realistic (variant reclassification), not added for decoration. Pure logic is separated from broker I/O, so it is tested without a broker.
- Spark where it earns its place. The GTEx melt uses RDD `flatMap` rather than a DataFrame melt, because the matrix is very wide (about 56k × 17k) and the DataFrame approach adds heavy planning overhead. Reasoning is in [`docs/architecture/spark_design.md`](docs/architecture/spark_design.md).
- Honest scope. No claimed cloud deployment, no fabricated benchmark numbers, no biological causation claims. The pandas-vs-Spark benchmark script ships unfilled so results come from real runs.

---

## Engineering lessons from running on real data

Unit tests on synthetic fixtures passed first. The first end-to-end run on real data then exposed bugs the fixtures could not:

| Problem found | Fix |
|---|---|
| cBioPortal API rejected the request shape (flat symbol array and `geneIdType` needed) | Corrected the request; added regression test |
| Mutation records carried only Entrez IDs | Attach gene symbols at ingestion time |
| GTEx median-TPM URL pointed at a retired bucket | Derive the URL from the configured base |
| Silver promotion was not idempotent: re-runs doubled the data | Made partitioned writes replace, not accumulate |
| Joins multiplied rows because many gene symbols are shared (non-coding RNA families) | Joined through a deduplicated symbol lookup |
| A redundant Airflow `TaskGroup >> TaskGroup` edge created a 5×5 fan-out | Removed it; DAG-structure test now guards it |

Local real-data run (gold layer): 78,733 genes · 299,936 ClinVar variants · 3,034,800 expression rows · 2,200 mutations · 2,235 subjects. The quality gate correctly warns on about 4.7% and 2.8% gene-symbol resolution gaps, which stay below the failure threshold.

---

## Quickstart

```bash
git clone https://github.com/habibashar786/Genome_Big_Data.git
cd Genome_Big_Data
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # adjust paths and optional NCBI key

pytest                                               # run the test suite
```

Run the pipeline stages as modules, in order:

```bash
python -m data_ingestion.ensembl_ingestor
python -m data_ingestion.clinvar_ingestor
python -m data_ingestion.cbioportal_ingestor
python -m data_ingestion.gtex_ingestor
python -m data_transformation.silver_promoters
python -m data_transformation.gold_builder
python -m analytics.run_views
python -m data_quality.run_checks
```

Spark needs Java; Windows setup notes are in [`docs/spark_setup.md`](docs/spark_setup.md). `CLINVAR_MAX_ROWS` in `.env` caps the dev-tier download.

---

## Status and roadmap

| Component | Status |
|---|---|
| Ingestion, data lake, star schema | Done |
| Spark, Kafka, Airflow | Done |
| Data-quality framework, analytics views | Done |
| Machine learning (variant pathogenicity, expression prediction, survival analysis, MLflow tracking) | Scoped, in progress |
| FastAPI service | Planned |
| React dashboard | Planned |
| Docker Compose for the full stack | Planned |

Progress across all 24 planned phases is tracked in [`docs/project_management/roadmap_gantt.md`](docs/project_management/roadmap_gantt.md); every design decision is logged in [`PROJECT_SCOPE.md`](PROJECT_SCOPE.md).

## Limitations

- Starts from analysis-ready data (called variants, quantified expression); no raw FASTQ/BAM processing.
- Expression is gene-level, not transcript-level.
- Ingestion is full-refresh; incremental loading exists only on the Kafka path.
- Gene linkage is symbol-based, which is a known limitation (documented in the data-model doc).
- Runs locally; the AWS architecture is documented, not deployed.

## Tech stack

Python · PySpark · Apache Kafka · Apache Airflow 3 · Parquet · SQL (star schema) · pydantic · pytest · Docker (planned) · FastAPI (planned) · React / Next.js (planned) · MLflow (planned)

## Author

Ashar Habib · Khobar, Saudi Arabia · [GitHub](https://github.com/habibashar786)
