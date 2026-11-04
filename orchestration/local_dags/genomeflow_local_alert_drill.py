"""One-use local callback drill with expected transient recovery and terminal failure."""
from datetime import datetime, timedelta, timezone

from airflow.sdk import dag, get_current_context, task

from orchestration.local_alerts import on_failure, on_retry, on_success


@dag(dag_id='genomeflow_local_retry_alert_once_v1', schedule='@once',
     start_date=datetime(2026, 10, 22, tzinfo=timezone.utc), catchup=False,
     is_paused_upon_creation=True, max_active_runs=1, max_active_tasks=1,
     dagrun_timeout=timedelta(minutes=5), default_args={'retries': 1, 'retry_delay': timedelta(seconds=5),
         'on_retry_callback': on_retry, 'on_failure_callback': on_failure, 'on_success_callback': on_success},
     tags=['local', 'expected-failure-drill'])
def retry_alert_drill():
    @task
    def transient():
        if get_current_context()['ti'].try_number == 1:
            raise ConnectionError('Controlled local transient ingestion outage')
        return 'recovered'

    @task
    def permanent():
        raise ConnectionError('Controlled local terminal ingestion outage')

    transient()
    permanent()


retry_alert_drill()
