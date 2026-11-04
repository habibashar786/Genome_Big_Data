"""Opt-in, bounded local scheduler acceptance; cached sources, isolated outputs."""
from datetime import datetime, timedelta, timezone

from airflow.sdk import dag, get_current_context, task


def local_multiomic():
    @task
    def run_stage(stage: str, upstream=None):
        from orchestration import local_acceptance
        context = get_current_context()
        return getattr(local_acceptance, stage)(context["run_id"])

    @task
    def verify_outputs(training):
        from orchestration.local_acceptance import verify
        context = get_current_context()
        kind = context["dag_run"].run_type
        return verify(context["run_id"], getattr(kind, "value", str(kind)), training)

    previous = run_stage.override(task_id="prepare")("prepare")
    for stage in ("silver", "gold", "spark", "quality", "analytics", "train"):
        previous = run_stage.override(task_id=stage)(stage, previous)
    verify_outputs(previous)


# Retain the development DAG's history without a recurring schedule. A fresh
# @once DAG supplies one actual scheduler-created run for the release check.
for identity in ("genomeflow_local_multiomic", "genomeflow_local_multiomic_once"):
    dag(dag_id=identity, schedule="@once",
        start_date=datetime(2026, 10, 21, tzinfo=timezone.utc), catchup=False,
        max_active_runs=1, max_active_tasks=1, max_consecutive_failed_dag_runs=1,
        is_paused_upon_creation=True, dagrun_timeout=timedelta(minutes=30),
        default_args={"retries": 0, "execution_timeout": timedelta(minutes=15)},
        tags=["local-acceptance"])(local_multiomic)()
