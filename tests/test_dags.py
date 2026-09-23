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
            "data_quality_gate", "analytics_views",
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
    }
