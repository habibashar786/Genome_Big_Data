"""Verify real scheduler retry/recovery and terminal local alert callbacks."""
import json
import time
from pathlib import Path

from run_daily_acceptance import command, query

DAG = 'genomeflow_local_retry_alert_once_v1'
OUT = Path('docs/project_management/evidence/fresh_ingestion_20261023')


def pause(value):
    command(['docker', 'compose', '-f', 'compose.airflow-local.yml', 'exec', '-T', 'airflow-local',
             'airflow', 'dags', 'pause' if value else 'unpause', DAG])


def main():
    before = query(f"SELECT count(*)::int FROM dag_run WHERE dag_id='{DAG}'")
    if before:
        raise RuntimeError('Drill identity already has history; inspect it rather than create duplicate runs')
    try:
        pause(False)
        deadline = time.monotonic()+300
        while time.monotonic() < deadline:
            runs = query(f"SELECT coalesce(json_agg(r),'[]'::json) FROM (SELECT run_id,run_type,state FROM dag_run WHERE dag_id='{DAG}') r")
            if runs and runs[0]['state'] in ('success', 'failed'):
                assert len(runs) == 1 and runs[0]['run_type'] == 'scheduled' and runs[0]['state'] == 'failed', runs
                tasks = query(f"SELECT json_agg(t) FROM (SELECT task_id,state,try_number FROM task_instance WHERE dag_id='{DAG}' ORDER BY task_id) t")
                assert next(t for t in tasks if t['task_id']=='transient')['state']=='success', tasks
                assert next(t for t in tasks if t['task_id']=='permanent')['state']=='failed', tasks
                events = [json.loads(p.read_text()) for p in Path('.tools/fresh-local-alerts-v1').glob('*.json')]
                events = [e for e in events if e['dag_id']==DAG and e['run_id']==runs[0]['run_id']]
                expected = {('transient','retry'),('transient','recovered'),('permanent','retry'),('permanent','failure')}
                if {(e['task_id'],e['event']) for e in events} == expected:
                    OUT.mkdir(parents=True, exist_ok=True)
                    (OUT/'retry_alert_drill.json').write_text(json.dumps({'expected_failure': True,
                        'scheduled_run':runs[0], 'tasks':tasks, 'events':events, 'passed':True,
                        'external_messages_sent':False, 'delivery':'durable local files read back by controller'},indent=2))
                    print('Retry/recovery and terminal local alert delivery passed',flush=True)
                    return
            time.sleep(2)
        raise TimeoutError('Drill completion or alert events missing')
    finally:
        pause(True)


if __name__ == '__main__':
    main()
