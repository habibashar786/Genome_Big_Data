"""Verify one real daily scheduler run; leave successful daily execution enabled."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"docs/project_management/evidence/effect_review_20261023"
DAG = "genomeflow_local_fresh_daily_v9"


def command(args):
    return subprocess.check_output(args, cwd=ROOT, text=True, stderr=subprocess.PIPE, timeout=45)


def query(sql):
    result = command(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "airflow",
        "-d", "genomeflow_acceptance_20261021", "-At", "-c", sql]).strip()
    return json.loads(result) if result else None


def runs():
    return query("SELECT coalesce(json_agg(r),'[]'::json) FROM (SELECT run_id,run_type,state,start_date,end_date,data_interval_start,data_interval_end "
        f"FROM dag_run WHERE dag_id='{DAG}' ORDER BY id) r")


def pause(value):
    command(["docker", "compose", "-f", "compose.airflow-local.yml", "exec", "-T", "airflow-local",
             "airflow", "dags", "pause" if value else "unpause", DAG])


def capture_terminal():
    history = runs()
    if len(history) != 1 or history[0]['state'] not in ('success', 'failed'):
        raise RuntimeError('Expected one retained terminal scheduler run')
    current = history[0]
    selected = current['run_id'].replace(chr(39), chr(39)*2)
    tasks = query("SELECT json_agg(t) FROM (SELECT task_id,state,try_number FROM task_instance "
                  f"WHERE dag_id='{DAG}' AND run_id='{selected}' ORDER BY task_id) t")
    paused = query(f"SELECT to_json(is_paused) FROM dag WHERE dag_id='{DAG}'")
    receipt = {'selected_run': current, 'tasks': tasks, 'all_runs_retained': history,
               'dag_paused': paused, 'schedule': '0 0 * * *', 'timezone': 'UTC',
               'new_run_count': 1, 'pipeline_passed': current['state']=='success',
               'fresh_acquisition_passed': all(t['state']=='success' for t in tasks if t['task_id'].startswith('ingest_')),
               'schedule_control': 'Leave enabled only after complete success; pause on failure; preserve history'}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'scheduled_run_database.json').write_text(json.dumps(receipt, indent=2))
    return receipt


def main():
    before = runs()
    if before:
        raise RuntimeError("This daily identity already has history; inspect retained evidence instead of triggering duplicate acceptance")
    if any(r["state"] in ("running", "queued") for r in before):
        raise RuntimeError("Wait for active acceptance runs to finish before a bounded schedule check")
    original_ids = {r["run_id"] for r in before}
    started = datetime.now(timezone.utc).isoformat()
    selected = None
    completed = False
    try:
        pause(False)
        deadline = time.monotonic()+180
        while time.monotonic() < deadline:
            new = [r for r in runs() if r["run_id"] not in original_ids]
            if new:
                assert len(new) == 1 and new[0]["run_type"] == "scheduled", new
                selected = new[0]["run_id"]
                print("Daily scheduler-created run observed:", selected, flush=True)
                break
            time.sleep(2)
        if selected is None:
            raise TimeoutError("No scheduled run was created within 180 seconds")
        deadline = time.monotonic()+4800
        previous = None
        while time.monotonic() < deadline:
            current = next(r for r in runs() if r["run_id"] == selected)
            task_states = query("SELECT coalesce(json_agg(t),'[]'::json) FROM (SELECT task_id,state,try_number FROM task_instance "
                f"WHERE dag_id='{DAG}' AND run_id='{selected.replace(chr(39), chr(39)*2)}' ORDER BY task_id) t")
            state_text = str([(t["task_id"],t["state"]) for t in task_states])
            if state_text != previous:
                print(state_text, flush=True)
                previous = state_text
            if current["state"] in ("success", "failed"):
                if current['state'] == 'failed':
                    pause(True)
                    capture_terminal()
                    raise RuntimeError('Fresh pipeline failed; terminal evidence retained and schedule paused')
                assert len(task_states) == 19 and all(t["state"] == "success" for t in task_states)
                break
            time.sleep(2)
        else:
            raise TimeoutError("Scheduled run did not finish within 4800 seconds")
        is_paused = query(f"SELECT to_json(is_paused) FROM dag WHERE dag_id='{DAG}'")
        after = runs()
        assert is_paused is False and len([r for r in after if r["run_id"] not in original_ids]) == 1
        OUT.mkdir(parents=True, exist_ok=True)
        receipt = {"started_utc": started, "completed_utc": datetime.now(timezone.utc).isoformat(),
            "selected_run": current, "tasks": task_states, "all_runs_retained": after,
            "dag_paused": False, "schedule": "0 0 * * *", "timezone": "UTC", "new_run_count": 1,
            "schedule_control": "Daily schedule remains enabled after success; controller pauses on failure; no manual trigger"}
        (OUT/"scheduled_run_database.json").write_text(json.dumps(receipt, indent=2))
        completed = True
        print("Daily scheduled acceptance passed; daily schedule remains enabled", flush=True)
    finally:
        if not completed:
            pause(True)


if __name__ == "__main__":
    if sys.argv[1:] == ['--inspect']:
        print(json.dumps(capture_terminal(), indent=2))
    else:
        main()
