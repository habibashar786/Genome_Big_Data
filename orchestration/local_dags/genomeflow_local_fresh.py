"""Fresh-source daily local research pipeline; no serving promotion."""
from datetime import datetime, timedelta, timezone

from airflow.sdk import dag, get_current_context, task
from airflow.sdk.definitions.timetables.interval import CronDataIntervalTimetable

from orchestration.local_alerts import on_failure, on_retry, on_success


@dag(dag_id='genomeflow_local_fresh_daily_v9',
     schedule=CronDataIntervalTimetable('0 0 * * *', timezone='UTC'),
     start_date=datetime(2026, 10, 22, tzinfo=timezone.utc), catchup=False,
     max_active_runs=1, max_active_tasks=1, max_consecutive_failed_dag_runs=3,
     is_paused_upon_creation=True, dagrun_timeout=timedelta(minutes=90),
     default_args={'retries': 0, 'execution_timeout': timedelta(minutes=20),
                   'on_retry_callback': on_retry, 'on_failure_callback': on_failure,
                   'on_success_callback': on_success}, tags=['local', 'fresh', 'daily', 'research-only'])
def fresh_daily():
    @task
    def prepare():
        from orchestration.fresh_pipeline import prepare
        return prepare(get_current_context()['run_id'])

    @task(retries=2, retry_delay=timedelta(seconds=30), retry_exponential_backoff=True,
          max_retry_delay=timedelta(minutes=2))
    def acquire(source, prepared):
        from orchestration.fresh_pipeline import ingest
        return ingest(get_current_context()['run_id'], source)

    @task
    def seal_snapshots(sources):
        from orchestration.fresh_pipeline import seal
        return seal(get_current_context()['run_id'])

    @task
    def run_stage(name, upstream):
        from orchestration.fresh_pipeline import stage
        return stage(name, get_current_context()['run_id'])

    @task(retries=2, retry_delay=timedelta(seconds=30))
    def track_model(training):
        from orchestration.fresh_pipeline import track
        return track(get_current_context()['run_id'])

    @task
    def verify_outputs(training, tracking):
        from orchestration.fresh_pipeline import verify
        context = get_current_context()
        kind = context['dag_run'].run_type
        return verify(context['run_id'], getattr(kind, 'value', str(kind)), training, tracking)

    prepared = prepare()
    sources = [acquire.override(task_id='ingest_'+name)(name, prepared) for name in
               ('ensembl', 'clinvar', 'cbioportal_clinical', 'cbioportal_mutation', 'gtex_expression', 'cbioportal_expression', 'hgnc_reference','ncbi_gene_reference')]
    archive=acquire.override(task_id='ingest_ensembl_archive_reference')('ensembl_archive_reference',[sources[0],sources[4]])
    previous = seal_snapshots([*sources,archive])
    for name in ('silver', 'gold', 'spark', 'quality', 'analytics', 'train'):
        previous = run_stage.override(task_id=name)(name, previous)
    verify_outputs(previous, track_model(previous))


fresh_daily()
