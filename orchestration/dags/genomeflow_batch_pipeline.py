"""
GenomeFlow — Phase 9: batch orchestration DAG.

This DAG is glue, not new logic. Every task below is a thin call into a
module already built and tested in Phases 4-8 (data_ingestion, data_transformation) --
Airflow's job here is sequencing, retries, and observability, not
reimplementing any of that work.

Pipeline shape (bronze -> silver -> gold -> Spark analytics):

    ingestion (5 parallel sources)
        -> silver_promotion (5 parallel, 1:1 with ingestion)
            -> gold_build (1 task, needs ALL 5 silver outputs -- dim_gene
               alone depends on Ensembl, but gold_builder.main() reads all
               five silver directories in one pass, so there is no
               meaningful way to start it before every source has landed)
                -> spark_analytics (2 parallel Spark demo jobs)

Deliberate scope decisions (documented here, not silently assumed):

  1. schedule=None (manual trigger only), not a cron/@daily schedule. Every
     ingestion task pulls from a real public endpoint (NCBI's ClinVar dump,
     cBioPortal's API, GTEx's GCS bucket) -- the ClinVar file alone is
     hundreds of MB. Auto-scheduling that on a laptop-based Airflow install
     would mean unattended multi-hundred-MB downloads with no monitoring in
     place yet (Phase 20 is Observability). A portfolio/demo project should
     run this on purpose, not by accident of the clock. Flip `schedule` to a
     cron string once Phase 20 adds alerting.

  2. Spark jobs run in-process (PythonOperator-style TaskFlow task calling
     each job's main() directly), not via SparkSubmitOperator against a
     cluster. spark_session.py builds a local[*] SparkSession -- there is no
     cluster to submit to yet (that's Phase 19, Cloud Architecture). When a
     real cluster exists, only spark_session.py's master URL needs to
     change; these tasks would switch to SparkSubmitOperator at that point,
     not be rewritten.

  3. Kafka (Phase 8) is NOT part of this DAG. The two consumer groups built
     in Phase 8 are long-running processes (they block on `consumer.poll()`
     indefinitely) -- that's the opposite of what an Airflow task is for
     (a task that finishes). Orchestrating "start this and let it run
     forever" belongs to a process supervisor or container orchestrator
     (Phase 16 Docker), not a DAG. The bounded, demo-safe piece of Phase 8
     (replaying a batch of events through the producer) is instead wired up
     as its own separate, manually-triggered DAG --
     see genomeflow_streaming_demo.py -- kept out of this DAG so a normal
     batch run never has an implicit Kafka-broker dependency.

  4. Each silver task takes its upstream ingestion task's bronze path as a
     parameter, but doesn't actually need the value -- BaseSilverPromoter.run()
     re-derives the latest bronze partition itself (see base_promoter.py).
     The parameter exists purely to make the dependency edge explicit and
     the run's lineage traceable in the Airflow UI/logs, not because the
     promoter needs it. Known limitation this inherits from Phase 5: if two
     ingestion runs for the same source landed on the same day, "latest
     partition" is ambiguous -- acceptable for a daily-cadence, manually
     triggered pipeline, revisit if this ever runs more than once a day.

  5. Imports of data_ingestion / data_transformation are done INSIDE each
     task function, not at module top level. Airflow's scheduler re-parses
     every DAG file on a short interval (DAG file processing) -- pulling in
     pandas/pyspark/requests at import time would slow that down for every
     DAG in the deployment, not just this one. Only `airflow` itself and the
     standard library are imported at module scope.

Local dev: `airflow standalone` (SQLite metadata DB, LocalExecutor) is
sufficient to run and inspect this DAG locally. Postgres-backed, containerized
Airflow is a Phase 16 concern, same as Kafka's docker-compose -- see
docs/architecture/orchestration_design.md for the full write-up including the
DAG diagram.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from airflow.decorators import dag, task
from airflow.utils.task_group import TaskGroup

DEFAULT_ARGS = {
    "owner": "genomeflow",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

# Network-heavy ingestion tasks (large files, third-party APIs) get a longer,
# slower retry backoff than the rest of the pipeline -- retrying a failed
# multi-hundred-MB download after 5 minutes is more considerate to the
# upstream host (and more likely to succeed) than hammering it immediately.
_INGESTION_RETRY_ARGS = {
    "retries": 3,
    "retry_delay": timedelta(minutes=10),
}


# ---------------------------------------------------------------------------
# Ingestion tasks (Phase 4 connectors)
# ---------------------------------------------------------------------------

@task(task_id="ensembl", **_INGESTION_RETRY_ARGS)
def ingest_ensembl() -> str:
    from data_ingestion.ensembl_ingestor import EnsemblGeneReferenceIngestor
    return str(EnsemblGeneReferenceIngestor().run())


@task(task_id="clinvar", **_INGESTION_RETRY_ARGS)
def ingest_clinvar() -> str:
    from data_ingestion.clinvar_ingestor import ClinVarIngestor
    return str(ClinVarIngestor().run())


@task(task_id="cbioportal_clinical", **_INGESTION_RETRY_ARGS)
def ingest_cbioportal_clinical() -> str:
    from data_ingestion.cbioportal_ingestor import CBioPortalClinicalIngestor
    return str(CBioPortalClinicalIngestor().run())


@task(task_id="cbioportal_mutation", **_INGESTION_RETRY_ARGS)
def ingest_cbioportal_mutation() -> str:
    from data_ingestion.cbioportal_ingestor import CBioPortalMutationIngestor
    return str(CBioPortalMutationIngestor().run())


@task(task_id="gtex", **_INGESTION_RETRY_ARGS)
def ingest_gtex() -> str:
    from data_ingestion.gtex_ingestor import GTExExpressionIngestor
    return str(GTExExpressionIngestor().run())


# ---------------------------------------------------------------------------
# Silver promotion tasks (Phase 5)
# ---------------------------------------------------------------------------

@task(task_id="ensembl")
def silver_ensembl(_bronze_path: str) -> str:
    from data_transformation.silver_promoters import EnsemblSilverPromoter
    return str(EnsemblSilverPromoter().run())


@task(task_id="clinvar")
def silver_clinvar(_bronze_path: str) -> str:
    from data_transformation.silver_promoters import ClinVarSilverPromoter
    return str(ClinVarSilverPromoter().run())


@task(task_id="cbioportal_clinical")
def silver_cbioportal_clinical(_bronze_path: str) -> str:
    from data_transformation.silver_promoters import CBioPortalClinicalSilverPromoter
    return str(CBioPortalClinicalSilverPromoter().run())


@task(task_id="cbioportal_mutation")
def silver_cbioportal_mutation(_bronze_path: str) -> str:
    from data_transformation.silver_promoters import CBioPortalMutationSilverPromoter
    return str(CBioPortalMutationSilverPromoter().run())


@task(task_id="gtex")
def silver_gtex(_bronze_path: str) -> str:
    from data_transformation.silver_promoters import GTExSilverPromoter
    return str(GTExSilverPromoter().run())


# ---------------------------------------------------------------------------
# Gold build (Phase 6) -- one task, needs every silver source
# ---------------------------------------------------------------------------

@task(task_id="gold_build")
def gold_build(
    _ensembl_silver: str,
    _clinvar_silver: str,
    _cbio_clinical_silver: str,
    _cbio_mutation_silver: str,
    _gtex_silver: str,
) -> str:
    from data_ingestion.config import settings
    from data_transformation import gold_builder

    gold_builder.main()
    return str(settings.gold_root)


# ---------------------------------------------------------------------------
# Spark analytics demos (Phase 7) -- run after gold so the ClinVar job's
# optional broadcast join against gold/dim_gene.parquet has something to
# join against, and so both jobs reflect the same pipeline run's data.
# ---------------------------------------------------------------------------

@task(task_id="clinvar_variant_burden")
def run_clinvar_spark_analytics(_gold_marker: str) -> str:
    from data_transformation.spark_clinvar_analytics import (
        main as clinvar_analytics_main,
    )
    clinvar_analytics_main()
    return "ran"


@task(task_id="gtex_full_melt")
def run_gtex_spark_melt(_gold_marker: str) -> str:
    from data_ingestion.config import settings

    if settings.gtex_file_mode != "full_per_sample":
        import logging

        logging.getLogger("airflow.task").info(
            "GTEX_FILE_MODE=%s -- skipping the full-mode Spark melt job. It only "
            "applies when GTEX_FILE_MODE=full_per_sample; gold_builder already "
            "built fact_expression via pandas for median_by_tissue mode.",
            settings.gtex_file_mode,
        )
        return "skipped (median_by_tissue mode)"

    from data_transformation.spark_gtex_melt import main as gtex_melt_main
    gtex_melt_main()
    return "ran"


@task(task_id="data_quality_gate")
def run_data_quality_gate(_clinvar_result: str, _gtex_result: str) -> str:
    from data_quality.run_checks import main as run_dq_checks
    report = run_dq_checks()
    return report.overall_status


@task(task_id="analytics_views")
def run_analytics_views(_clinvar_result: str, _gtex_result: str) -> str:
    from analytics.run_views import main as run_views
    row_counts = run_views()
    return f"{len(row_counts)} views materialized"


@task(task_id="ml_pipeline")
def run_ml_pipeline_task(_analytics_marker: str) -> str:
    from ml.run_pipeline import run_ml_pipeline
    model_path = run_ml_pipeline()
    return f"Model saved at {model_path}"


@dag(
    dag_id="genomeflow_batch_pipeline",
    description="GenomeFlow bronze -> silver -> gold -> Spark analytics -> DQ -> Analytics -> ML batch pipeline (Phases 4-12)",
    schedule=None,
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    catchup=False,
    default_args=DEFAULT_ARGS,
    tags=["genomeflow", "batch", "phase12"],
)
def genomeflow_batch_pipeline():
    with TaskGroup(group_id="ingestion"):
        ensembl_bronze = ingest_ensembl()
        clinvar_bronze = ingest_clinvar()
        cbio_clinical_bronze = ingest_cbioportal_clinical()
        cbio_mutation_bronze = ingest_cbioportal_mutation()
        gtex_bronze = ingest_gtex()

    with TaskGroup(group_id="silver_promotion"):
        ensembl_silver = silver_ensembl(ensembl_bronze)
        clinvar_silver = silver_clinvar(clinvar_bronze)
        cbio_clinical_silver = silver_cbioportal_clinical(cbio_clinical_bronze)
        cbio_mutation_silver = silver_cbioportal_mutation(cbio_mutation_bronze)
        gtex_silver = silver_gtex(gtex_bronze)

    gold_marker = gold_build(
        ensembl_silver, clinvar_silver, cbio_clinical_silver, cbio_mutation_silver, gtex_silver,
    )

    with TaskGroup(group_id="spark_analytics"):
        clinvar_analytics_result = run_clinvar_spark_analytics(gold_marker)
        gtex_melt_result = run_gtex_spark_melt(gold_marker)

    quality_gate = run_data_quality_gate(clinvar_analytics_result, gtex_melt_result)
    analytics_marker = run_analytics_views(clinvar_analytics_result, gtex_melt_result)
    quality_gate >> analytics_marker
    run_ml_pipeline_task(analytics_marker)


genomeflow_batch_pipeline()
