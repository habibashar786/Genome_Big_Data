# Phase 9 — Airflow Orchestration Design

## Why Airflow, and why now

Phases 4-8 built five working pieces (four ingestors, five silver promoters,
one gold builder, two Spark jobs, a Kafka producer/consumer pair) that, until
now, only ran because someone manually executed each `__main__` block in the
right order. Phase 9 doesn't add new data logic — it makes that order,
retries, and dependency graph explicit and inspectable instead of "a
sequence a person has to remember."

## Two DAGs, not one

| DAG | File | Trigger | Depends on a live broker? |
|---|---|---|---|
| `genomeflow_batch_pipeline` | `orchestration/dags/genomeflow_batch_pipeline.py` | Manual (`schedule=None`) | No |
| `genomeflow_streaming_demo` | `orchestration/dags/genomeflow_streaming_demo.py` | Manual (`schedule=None`) | Yes — Kafka must be up |

Kafka's two consumer groups (Phase 8) are long-running processes that block
on `consumer.poll()` forever. Airflow tasks are supposed to finish. Rather
than force that mismatch into one DAG (e.g. a task that "starts a consumer
and immediately marks itself successful," which would prove nothing was
actually consumed), the streaming DAG only wraps the bounded, replayable
piece — the producer — and the batch DAG stays entirely free of any Kafka
dependency. This is a scope decision made for this phase, not a gap to
revisit until Phase 16 containerizes Kafka + Airflow together.

## `genomeflow_batch_pipeline` — task graph

```mermaid
flowchart TD
    subgraph ingestion [Ingestion — Phase 4]
        I1[ensembl]
        I2[clinvar]
        I3[cbioportal_clinical]
        I4[cbioportal_mutation]
        I5[gtex]
    end

    subgraph silver [Silver promotion — Phase 5]
        S1[ensembl]
        S2[clinvar]
        S3[cbioportal_clinical]
        S4[cbioportal_mutation]
        S5[gtex]
    end

    G[gold_build — Phase 6]

    subgraph spark [Spark analytics — Phase 7]
        P1[clinvar_variant_burden]
        P2[gtex_full_melt]
    end

    I1 --> S1 --> G
    I2 --> S2 --> G
    I3 --> S3 --> G
    I4 --> S4 --> G
    I5 --> S5 --> G
    G --> P1
    G --> P2
```

`gold_build` is a single task, not five parallel ones, because
`gold_builder.main()` reads all five silver directories in one pass to build
the star schema (`dim_gene` alone needs Ensembl; `fact_mutation` needs
cBioPortal mutation + clinical + Ensembl). There's no correct partial order
to split it into — it's one unit of work.

`spark_analytics` runs after `gold_build`, not in parallel with it, so the
ClinVar job's optional broadcast join against `gold/dim_gene.parquet`
(see `spark_clinvar_analytics.py`) has something real to join against, and
so both Spark jobs reflect the same pipeline run's data rather than a
possibly-stale previous gold build.

## Decisions worth flagging explicitly

**Manual trigger, not a schedule.** Every ingestion task pulls from a real
public endpoint — NCBI's ClinVar dump (hundreds of MB compressed), the
cBioPortal API, GTEx's GCS bucket. Auto-scheduling that (e.g. `@daily`) on a
local dev install, before Phase 20 (Observability) adds any alerting, means
unattended multi-hundred-MB downloads nobody is watching. `schedule=None`
keeps every run intentional. Revisit once alerting exists.

**Spark runs in-process, not via `SparkSubmitOperator`.** `spark_session.py`
builds a `local[*]` SparkSession — there's no cluster yet (that's Phase 19).
Each Spark task is a plain TaskFlow task that imports the job's `main()` and
calls it directly, in the same worker process. When a real cluster exists,
`spark_session.py`'s master URL changes and these two tasks become
`SparkSubmitOperator` calls — the job code itself (`spark_clinvar_analytics.py`,
`spark_gtex_melt.py`) doesn't change either way.

**Business-logic imports are inside task functions, not at DAG-file module
scope.** Airflow's DAG processor re-parses every DAG file on a short,
repeating interval. Importing pandas/pyspark/requests at module import time
would slow that reparsing down for every DAG in the deployment, not just
this one — only `airflow` and the standard library are imported at module
scope in both DAG files.

**Silver tasks take their ingestion task's return value as a parameter they
don't use.** `BaseSilverPromoter.run()` re-derives "the latest bronze
partition" itself (see `base_promoter.py`) rather than being told which
partition to read. The parameter exists to make the dependency edge and
lineage visible in the Airflow UI, not because the promoter needs the value.
This inherits a known limitation from Phase 5: if a source were ingested
twice in one day, "latest partition" is ambiguous. Fine for a manually
triggered, at-most-daily pipeline; would need a real partition handoff
(e.g. via XCom, actually consumed this time) if run-frequency ever increases.

## Running this locally

Airflow 2 reached end-of-life in April 2026; this project targets
**Airflow 3** (current stable line), pinned in `requirements.txt`. For local
development, `airflow standalone` (SQLite metadata DB, a single
LocalExecutor process, an auto-generated admin login printed to the
console) is enough to load and run both DAGs — no Postgres, no containers.
That mirrors the Phase 8 decision to test Kafka against a standalone
single-broker `docker-compose` file before Phase 16 containerizes the whole
stack together: get the phase's logic proven correct first, defer
production-shaped infrastructure to the phase that's actually about
infrastructure.

```bash
export AIRFLOW_HOME=~/airflow_genomeflow   # keep this project's metadata DB separate from any other local Airflow
export AIRFLOW__CORE__DAGS_FOLDER=$(pwd)/orchestration/dags
airflow standalone
```

Then open the printed local URL, log in with the printed admin credentials,
and trigger `genomeflow_batch_pipeline` from the UI (or
`airflow dags trigger genomeflow_batch_pipeline` from the CLI once
`airflow standalone` is running).

## What Phase 9 deliberately does not add

- **No data-quality gate between silver and gold.** That's Phase 10 — this
  DAG orchestrates what Phases 4-8 already validated, it doesn't add new
  validation of its own.
- **No SLAs, alerting, or metrics export.** Phase 20 (Observability).
- **No containerized Airflow deployment.** Phase 16 (Docker), same as Kafka.
- **No cloud-managed orchestrator (MWAA / Cloud Composer / Astronomer).**
  Phase 19 (Cloud Architecture) is where a deployment target gets chosen;
  Phase 9's job is a correct, portable DAG that would run the same way on
  any of them.
