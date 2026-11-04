"""
DAG integrity tests for Phase 9.

These deliberately don't run any task logic (no network calls, no Spark, no
Kafka) — that's already covered by the Phase 4-8 unit tests exercising the
underlying modules directly. What's new in Phase 9, and what these tests
actually validate, is the DAG *structure* itself: both files parse without
error (which also catches an accidental import cycle, since Airflow raises
on cycles at parse time), the expected tasks exist, and the dependency edges
described in docs/architecture/orchestration_design.md are the edges that
actually got built.

Requires apache-airflow installed locally (see requirements.txt) -- same
expectation as tests/conftest.py's `spark` fixture requiring pyspark for
Phase 7's tests.
"""

from __future__ import annotations

from pathlib import Path

from airflow.models import DagBag

DAGS_FOLDER = str(Path(__file__).resolve().parent.parent / "orchestration" / "dags")


def _load_dagbag() -> DagBag:
    return DagBag(dag_folder=DAGS_FOLDER)


def test_dag_folder_has_no_import_errors():
    dagbag = _load_dagbag()
    assert dagbag.import_errors == {}, (
        f"DAG file(s) failed to import: {dagbag.import_errors}"
    )


def test_both_dags_are_discovered():
    dagbag = _load_dagbag()
    assert set(dagbag.dag_ids) == {
        "genomeflow_batch_pipeline",
        "genomeflow_streaming_demo",
    }


def test_batch_pipeline_has_expected_tasks():
    dagbag = _load_dagbag()
    dag = dagbag.get_dag("genomeflow_batch_pipeline")
    assert dag is not None

    expected_task_ids = {
        "ingestion.ensembl", "ingestion.clinvar", "ingestion.cbioportal_clinical",
        "ingestion.cbioportal_mutation", "ingestion.gtex",
        "silver_promotion.ensembl", "silver_promotion.clinvar",
        "silver_promotion.cbioportal_clinical", "silver_promotion.cbioportal_mutation",
        "silver_promotion.gtex",
        "gold_build",
        "spark_analytics.clinvar_variant_burden", "spark_analytics.gtex_full_melt",
        "data_quality_gate", "analytics_views", "ml_pipeline",
    }
    assert set(dag.task_ids) == expected_task_ids



def test_batch_pipeline_is_manually_triggered():
    """See orchestration_design.md: every ingestion task hits a real public
    endpoint, so this pipeline must never run on an implicit schedule."""
    dagbag = _load_dagbag()
    dag = dagbag.get_dag("genomeflow_batch_pipeline")
    assert type(dag.timetable).__name__ == "NullTimetable"


def test_gold_build_depends_on_every_silver_task():
    dagbag = _load_dagbag()
    dag = dagbag.get_dag("genomeflow_batch_pipeline")
    gold_task = dag.get_task("gold_build")

    expected_upstream = {
        "silver_promotion.ensembl", "silver_promotion.clinvar",
        "silver_promotion.cbioportal_clinical", "silver_promotion.cbioportal_mutation",
        "silver_promotion.gtex",
    }
    assert set(gold_task.upstream_task_ids) == expected_upstream


def test_each_silver_task_depends_only_on_its_own_source():
    """Guards against a copy-paste mistake wiring e.g. clinvar's silver task
    to the gtex ingestion task instead of clinvar's."""
    dagbag = _load_dagbag()
    dag = dagbag.get_dag("genomeflow_batch_pipeline")

    source_names = ["ensembl", "clinvar", "cbioportal_clinical", "cbioportal_mutation", "gtex"]
    for source in source_names:
        silver_task = dag.get_task(f"silver_promotion.{source}")
        assert silver_task.upstream_task_ids == {f"ingestion.{source}"}, (
            f"silver_promotion.{source} should depend on ingestion.{source} only, "
            f"got {silver_task.upstream_task_ids}"
        )


def test_spark_tasks_depend_on_gold_build():
    dagbag = _load_dagbag()
    dag = dagbag.get_dag("genomeflow_batch_pipeline")

    for task_id in ("spark_analytics.clinvar_variant_burden", "spark_analytics.gtex_full_melt"):
        task = dag.get_task(task_id)
        assert "gold_build" in task.upstream_task_ids


def test_streaming_demo_has_one_task_and_default_params():
    dagbag = _load_dagbag()
    dag = dagbag.get_dag("genomeflow_streaming_demo")
    assert dag is not None
    assert dag.task_ids == ["replay_clinvar_events"]
    assert dag.params["limit"] == 500
    assert dag.params["corruption_rate"] == 0.05


def test_data_quality_gate_depends_on_both_spark_tasks():
    """The DQ gate reads gold tables the Spark tasks may have touched, so it
    must not run until both spark_analytics tasks are done."""
    dagbag = _load_dagbag()
    dag = dagbag.get_dag("genomeflow_batch_pipeline")
    dq_task = dag.get_task("data_quality_gate")
    assert dq_task.upstream_task_ids == {
        "spark_analytics.clinvar_variant_burden", "spark_analytics.gtex_full_melt",
    }


def test_analytics_views_depends_on_both_spark_tasks():
    """analytics_views reads gold tables the Spark tasks may have touched,
    so it must not run until both spark_analytics tasks are done -- same
    reasoning as data_quality_gate."""
    dagbag = _load_dagbag()
    dag = dagbag.get_dag("genomeflow_batch_pipeline")
    av_task = dag.get_task("analytics_views")
    assert av_task.upstream_task_ids == {
        "spark_analytics.clinvar_variant_burden", "spark_analytics.gtex_full_melt",
        "data_quality_gate",
    }


def test_daily_local_dag_contract():
    folder = Path(__file__).resolve().parent.parent/'orchestration/local_dags'
    bag = DagBag(dag_folder=str(folder))
    assert bag.import_errors == {}
    dag = bag.get_dag('genomeflow_local_multiomic_daily_v1')
    assert dag is not None and len(dag.tasks) == 9
    assert dag.catchup is False and dag.max_active_runs == 1
    assert dag.get_task('track_model').retries == 2
    assert dag.get_task('track_model').upstream_task_ids == {'train'}
    assert dag.get_task('verify_outputs').upstream_task_ids == {'train', 'track_model'}
    assert dag.timetable.expression == '0 0 * * *'


def test_daily_timetable_advances_one_utc_day():
    from datetime import timedelta

    from airflow.timetables.base import TimeRestriction
    from airflow.timetables.interval import CronDataIntervalTimetable
    folder = Path(__file__).resolve().parent.parent/'orchestration/local_dags'
    dag = DagBag(dag_folder=str(folder)).get_dag('genomeflow_local_multiomic_daily_v1')
    restriction = TimeRestriction(earliest=dag.start_date, latest=None, catchup=False)
    timetable = CronDataIntervalTimetable(dag.timetable.expression, timezone=dag.timetable.timezone)
    first = timetable.next_dagrun_info(last_automated_data_interval=None, restriction=restriction)
    second = timetable.next_dagrun_info(last_automated_data_interval=first.data_interval, restriction=restriction)
    assert first.data_interval.end-first.data_interval.start == timedelta(days=1)
    assert second.run_after-first.run_after == timedelta(days=1)
    assert second.run_after.hour == 0


def test_fresh_daily_sources_retry_and_alert_contract():
    folder = Path(__file__).resolve().parent.parent/'orchestration/local_dags'
    dag = DagBag(dag_folder=str(folder)).get_dag('genomeflow_local_fresh_daily_v9')
    assert dag is not None and len(dag.tasks) == 19 and dag.catchup is False
    assert dag.max_active_runs == 1
    assert len(dag.get_task('seal_snapshots').upstream_task_ids) == 9
    for task in dag.tasks:
        assert task.on_failure_callback and task.on_retry_callback
        if task.task_id.startswith('ingest_'):
            assert task.retries == 2 and task.retry_exponential_backoff
    assert dag.get_task('verify_outputs').upstream_task_ids == {'train', 'track_model'}
    assert dag.get_task('ingest_ensembl_archive_reference').upstream_task_ids == {'ingest_ensembl','ingest_gtex_expression'}


def test_local_alert_drill_is_bounded_and_paused_by_default():
    folder = Path(__file__).resolve().parent.parent/'orchestration/local_dags'
    dag = DagBag(dag_folder=str(folder)).get_dag('genomeflow_local_retry_alert_once_v1')
    assert set(dag.task_ids) == {'transient', 'permanent'}
    assert dag.is_paused_upon_creation is True and dag.max_active_runs == 1
    assert all(task.retries == 1 and task.on_success_callback for task in dag.tasks)
