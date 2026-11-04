"""
GenomeFlow — optional, manually-triggered DAG that replays a bounded batch of
ClinVar silver rows through the Phase 8 Kafka producer.

This is intentionally NOT part of genomeflow_batch_pipeline.py -- see that
file's module docstring, decision #3. It exists only to give the Kafka
pipeline something demoable/triggerable from the Airflow UI, without making
a normal batch run implicitly depend on a broker being up.

Prerequisites this DAG does NOT check for you (Airflow can't easily verify a
live broker from inside a DAG-parse-time check, so this is a doc note, not
code):
  1. A Kafka broker reachable at KAFKA_BOOTSTRAP_SERVERS (see
     infrastructure/docker/kafka-dev-single-broker.docker-compose.yml --
     `docker compose up` that file before running this DAG).
  2. clinvar silver data must already exist (run genomeflow_batch_pipeline
     at least once first) -- run_producer() reads from data_lake/silver/clinvar.

If the broker isn't up, this task fails fast with a connection error from
kafka-python -- that's the correct behavior (loud failure, not a silent
no-op), not a bug to work around here.
"""

from __future__ import annotations

from datetime import datetime, timezone

from airflow.decorators import dag, task

DEFAULT_ARGS = {
    "owner": "genomeflow",
    "retries": 0,  # a broker-down failure shouldn't be retried blindly; fix the broker first
    "email_on_failure": False,
}


@task(task_id="replay_clinvar_events")
def replay_clinvar_events() -> str:
    """Sends `params.limit` ClinVar silver rows to Kafka, deliberately
    corrupting `params.corruption_rate` of them so the DLQ path (Phase 8)
    has something to catch. Defaults (set on the @dag below) are demo-sized,
    not a full replay -- override limit/corruption_rate in the "Trigger DAG
    w/ config" UI, or `airflow dags trigger -c '{"limit": 5000}' ...`, for a
    bigger run. Read via get_current_context() rather than as function
    parameters, since TaskFlow args aren't Jinja-rendered against `params`
    by default without extra DAG-level config -- this is the reliable way to
    pick up a per-run override.
    """
    from airflow.sdk import get_current_context

    from streaming.producer import run_producer

    context = get_current_context()
    limit = context["params"]["limit"]
    corruption_rate = context["params"]["corruption_rate"]

    run_producer(corruption_rate=corruption_rate, limit=limit)
    return f"sent {limit} events (corruption_rate={corruption_rate})"


@dag(
    dag_id="genomeflow_streaming_demo",
    description="Manually-triggered demo: replay ClinVar silver rows through the Phase 8 Kafka producer",
    schedule=None,
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    catchup=False,
    default_args=DEFAULT_ARGS,
    tags=["genomeflow", "streaming", "phase9", "demo"],
    params={"limit": 500, "corruption_rate": 0.05},
)
def genomeflow_streaming_demo():
    replay_clinvar_events()


genomeflow_streaming_demo()
