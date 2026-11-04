"""Durable local-only retry/failure events. No messages leave this machine."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from orchestration.local_acceptance import ROOT

ALERT_ROOT = ROOT/'.tools/fresh-local-alerts-v1'


def emit(dag_id: str, run_id: str, task_id: str, attempt: int, event: str, error_type: str = '') -> dict:
    key = hashlib.sha256(json.dumps([dag_id, run_id, task_id, attempt, event]).encode()).hexdigest()
    record = {'id': key, 'dag_id': dag_id, 'run_id': run_id, 'task_id': task_id,
              'attempt': attempt, 'event': event, 'error_type': error_type,
              'created_utc': datetime.now(timezone.utc).isoformat(), 'delivery': 'local_file',
              'action': 'Inspect the task log in local Airflow; reconcile source/manifest before retrying.'}
    ALERT_ROOT.mkdir(parents=True, exist_ok=True)
    target = ALERT_ROOT/(key+'.json')
    try:
        with target.open('x', encoding='utf-8') as handle:
            json.dump(record, handle, indent=2)
    except FileExistsError:
        return json.loads(target.read_text(encoding='utf-8'))
    return record


def _callback(context: dict, event: str):
    ti = context['ti']
    return emit(ti.dag_id, ti.run_id, ti.task_id, ti.try_number, event,
                type(context['exception']).__name__ if context.get('exception') else '')


def on_retry(context):
    return _callback(context, 'retry')


def on_failure(context):
    return _callback(context, 'failure')


def on_success(context):
    if context['ti'].try_number > 1:
        return _callback(context, 'recovered')
    return None
