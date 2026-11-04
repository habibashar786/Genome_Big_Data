"""Daily cached-source local pipeline with required MLflow persistence."""
from datetime import datetime, timedelta, timezone

from airflow.sdk import dag, get_current_context, task
from airflow.sdk.definitions.timetables.interval import CronDataIntervalTimetable


@dag(dag_id='genomeflow_local_multiomic_daily_v1', schedule=CronDataIntervalTimetable('0 0 * * *', timezone='UTC'),
     start_date=datetime(2026, 10, 21, tzinfo=timezone.utc), catchup=False,
     max_active_runs=1, max_active_tasks=1, max_consecutive_failed_dag_runs=3,
     is_paused_upon_creation=True, dagrun_timeout=timedelta(minutes=45),
     default_args={'retries': 0, 'execution_timeout': timedelta(minutes=15)},
     tags=['local', 'daily', 'research-only', 'cached-source'])
def daily_multiomic():
    @task
    def run_stage(name, upstream=None):
        from orchestration.daily_pipeline import stage
        return stage(name, get_current_context()['run_id'])

    @task(retries=2, retry_delay=timedelta(seconds=30))
    def track_model(training):
        from orchestration.daily_pipeline import track
        return track(get_current_context()['run_id'])

    @task
    def verify_outputs(training, tracking):
        from orchestration.daily_pipeline import verify
        context = get_current_context()
        kind = context['dag_run'].run_type
        return verify(context['run_id'], getattr(kind, 'value', str(kind)), training, tracking)

    previous = run_stage.override(task_id='prepare')('prepare')
    for name in ('silver', 'gold', 'spark', 'quality', 'analytics', 'train'):
        previous = run_stage.override(task_id=name)(name, previous)
    verify_outputs(previous, track_model(previous))


daily_multiomic()
