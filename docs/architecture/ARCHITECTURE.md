# GenomeFlow — Phase 3: System Architecture

All diagrams are Mermaid so they render natively on GitHub. Everything under "AWS — documented, not deployed" is explicitly a design artifact, not a claim of executed infrastructure, per the project's non-negotiable rules (see `PROJECT_SCOPE.md`).

## 1. High-level architecture

```mermaid
flowchart LR
    A[Public genomic sources] --> B[Ingestion layer]
    B --> C[Data lake: bronze / silver / gold]
    C --> D[(PostgreSQL warehouse)]
    C --> E[ML / MLflow]
    D --> F[FastAPI]
    E --> F
    F --> G[React dashboard]
```

## 2. Detailed architecture

```mermaid
flowchart TB
    subgraph Sources
        S1[GTEx bulk RNA-seq]
        S2[ClinVar VCF / tab-delimited]
        S3[cBioPortal REST API]
        S4[Ensembl reference]
    end
    subgraph Ingestion
        I1[Python batch pull]
        I2[Kafka producer: ClinVar release events]
    end
    subgraph Orchestration
        AF[Airflow DAGs]
    end
    subgraph Lakehouse
        BR[Bronze: raw Parquet]
        SI[Silver: cleaned, conformed]
        GO[Gold: star schema aggregates]
    end
    subgraph Processing
        SP[PySpark ETL]
        DQ[Data quality gate]
    end
    subgraph Serving
        PG[(PostgreSQL warehouse)]
        ML[ML training + MLflow registry]
        API[FastAPI]
        FE[React / Next.js dashboard]
    end

    S1 --> I1
    S3 --> I1
    S4 --> I1
    S2 --> I2
    I1 --> BR
    I2 --> BR
    AF --> SP
    BR --> SP --> SI
    SI --> DQ --> GO
    GO --> PG
    GO --> ML
    PG --> API
    ML --> API
    API --> FE
```

## 3. Data flow diagram

```mermaid
flowchart LR
    A[Raw GCT / VCF / JSON files] -->|as-is copy| B[Bronze: raw + ingestion metadata]
    B -->|schema enforcement, dedup, build check| C[Silver: typed, GRCh38-conformed]
    C -->|aggregation, joins, quality gate| D[Gold: dim_gene, dim_sample, fact_variant, fact_expression]
    D -->|load| E[(PostgreSQL star schema)]
    E -->|feature extraction| F[ML feature tables]
```

## 4. ETL flow — worked example (GTEx expression matrix)

```mermaid
flowchart TB
    A[GTEx gene TPM matrix .gct.gz] --> B[Read wide matrix into Spark DataFrame]
    B --> C[Melt: wide to long - gene x sample to gene, sample, tpm]
    C --> D[Broadcast join to dim_gene on Ensembl ID]
    D --> E[Join to dim_sample on sample ID]
    E --> F[Cast types, drop nulls, flag out-of-range TPM]
    F --> G[Write Parquet partitioned by tissue]
```

## 5. Kafka flow — ClinVar event simulation

```mermaid
flowchart LR
    A[ClinVar weekly release] --> B[Producer: one event per new/updated variant]
    B --> C{{Topic: clinvar_variant_events}}
    C --> D[Consumer group: bronze writer]
    C --> E[Consumer group: pathogenic-flip alerting]
    D --> F[Bronze Parquet append]
    D -->|malformed record| G[[Dead-letter topic: clinvar_dlq]]
```

## 6. Airflow DAG architecture

```mermaid
flowchart TB
    A[genomic_ingestion_dag start] --> B[validate_source_files]
    B --> C[load_to_bronze]
    C --> D[spark_transform_silver]
    D --> E[data_quality_gate]
    E -->|pass| F[build_gold_aggregates]
    E -->|fail| H[alert + halt DAG]
    F --> G[refresh_analytics_views]
    G --> I[trigger_ml_training_dag]
```

## 7. Data lake architecture

```mermaid
flowchart TB
    subgraph Bronze[Bronze - raw, append-only]
        B1[Partitioned by: source, ingestion_date]
        B2[Parquet, snappy compression]
    end
    subgraph Silver[Silver - cleaned, conformed]
        S1[Partitioned by: chromosome, reference_build]
        S2[Schema enforced, deduplicated]
    end
    subgraph Gold[Gold - analytics-ready]
        G1[Partitioned by: tissue / study]
        G2[Star schema: fact + dim tables]
    end
    Bronze --> Silver --> Gold
```

## 8. ML pipeline

```mermaid
flowchart LR
    A[Gold feature tables] --> B[Train/val/test split - stratified]
    B --> C[Baseline: logistic regression]
    B --> D[Candidate: XGBoost / LightGBM]
    C --> E[Evaluation: ROC-AUC, PR-AUC, F1, calibration]
    D --> E
    E --> F[MLflow tracking + model registry]
    F --> G[SHAP explainability report]
    G --> H[Promote to staging if metrics pass]
```

## 9. API architecture

```mermaid
flowchart TB
    A[FastAPI app] --> B[/genes/]
    A --> C[/variants/]
    A --> D[/samples/]
    A --> E[/analytics/]
    A --> F[/predict/]
    A --> G[/health/]
    B --> H[(PostgreSQL warehouse)]
    C --> H
    D --> H
    E --> H
    F --> I[MLflow model registry]
    A --> J[Pydantic validation + structured logging]
```

## 10. Cloud deployment architecture (AWS — documented, not deployed)

```mermaid
flowchart TB
    subgraph AWS[AWS - documented only, not executed]
        S3B[S3: bronze / silver / gold buckets]
        EMR[EMR or Glue: Spark ETL]
        MWAA[Managed Airflow - MWAA]
        MSK[Managed Kafka - MSK]
        RDS[RDS PostgreSQL]
        SM[SageMaker or self-hosted MLflow]
        ECS[ECS / Fargate: FastAPI + React]
        CW[CloudWatch: monitoring]
    end
    S3B --> EMR --> S3B
    MWAA --> EMR
    MSK --> S3B
    S3B --> RDS
    RDS --> SM
    RDS --> ECS
    SM --> ECS
    ECS --> CW
```

---

## Key architecture decisions

| Decision | Why | Alternatives considered | Trade-offs / scalability / cost |
|---|---|---|---|
| Lakehouse (bronze/silver/gold) instead of a single flat warehouse | Mirrors real genomics pipelines; supports reprocessing without re-ingesting raw files | Single-stage ETL straight to Postgres | More local complexity; storage cost near-zero on disk, non-trivial at scale (S3 storage + EMR compute) |
| Kafka scoped to ClinVar only | ClinVar's weekly release cadence is genuinely event-shaped; GTEx/cBioPortal are static batch releases | Kafka in front of every source (decorative) | Keeps Kafka honest, not ornamental; failure mode is consumer lag on burst updates, mitigated with consumer groups + DLQ |
| Airflow instead of cron/manual scripts | Retries, backfills, dependency graphs are real signal | Cron + shell scripts | Adds webserver/scheduler overhead locally via Docker; justified by DAG-level observability |
| React/Next.js instead of Streamlit | Full-stack delivery signal; forces a real API contract | Streamlit (original brief default) | More integration surface (CORS, state); FastAPI becomes the single source of truth regardless of frontend |
| AWS as the one documented cloud target | Depth over breadth | Multi-cloud diagrams (AWS+Azure+GCP) | Zero deployment cost incurred; story stays defensible because it is explicitly not claimed as executed |

## Validation for this phase
- Every diagram traces back to a component already named in Phase 0–2 (no undiscussed technology introduced here)
- No diagram implies cloud execution that hasn't happened
- React replaces Streamlit consistently across diagrams 2, 9, and 10 (not just mentioned once and forgotten)
