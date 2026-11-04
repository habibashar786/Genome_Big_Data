"""Bound one real @once scheduler-created run outside Airflow task execution.

The @once timetable bounds creation; pause after its tasks finish. Never
triggers a manual DAG run, alters task states or modifies serving databases.
"""
from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"docs/project_management/evidence/multiomic_airflow_20261021"
DAG = "genomeflow_local_multiomic_once"


def command(args):
    return subprocess.check_output(args, cwd=ROOT, text=True, stderr=subprocess.PIPE, timeout=45)


def query(sql):
    result = command(["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "airflow",
        "-d", "genomeflow_acceptance_20261021", "-At", "-c", sql]).strip()
    return json.loads(result) if result else None


def runs():
    return query("SELECT coalesce(json_agg(r),'[]'::json) FROM (SELECT run_id,run_type,state,start_date,end_date "
        f"FROM dag_run WHERE dag_id='{DAG}' ORDER BY id) r")


def pause(value):
    command(["docker", "compose", "-f", "compose.airflow-local.yml", "exec", "-T", "airflow-local",
             "airflow", "dags", "pause" if value else "unpause", DAG])


def main():
    before = runs()
    if before:
        raise RuntimeError("This @once identity already has run history; use a fresh versioned DAG/start/run namespace for a new scheduled proof")
    if any(r["state"] in ("running", "queued") for r in before):
        raise RuntimeError("Wait for active acceptance runs to finish before a bounded schedule check")
    original_ids = {r["run_id"] for r in before}
    started = datetime.now(timezone.utc).isoformat()
    selected = None
    try:
        pause(False)
        deadline = time.monotonic()+180
        while time.monotonic() < deadline:
            new = [r for r in runs() if r["run_id"] not in original_ids]
            if new:
                assert len(new) == 1 and new[0]["run_type"] == "scheduled", new
                selected = new[0]["run_id"]
                print("Single @once scheduler-created run observed:", selected, flush=True)
                break
            time.sleep(2)
        if selected is None:
            raise TimeoutError("No scheduled run was created within 180 seconds")
        deadline = time.monotonic()+900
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
                assert current["state"] == "success", current
                assert len(task_states) == 8 and all(t["state"] == "success" for t in task_states)
                break
            time.sleep(2)
        else:
            raise TimeoutError("Scheduled run did not finish within 900 seconds")
        pause(True)
        is_paused = query(f"SELECT to_json(is_paused) FROM dag WHERE dag_id='{DAG}'")
        after = runs()
        assert is_paused is True and len([r for r in after if r["run_id"] not in original_ids]) == 1
        OUT.mkdir(parents=True, exist_ok=True)
        receipt = {"started_utc": started, "completed_utc": datetime.now(timezone.utc).isoformat(),
            "selected_run": current, "tasks": task_states, "all_runs_retained": after,
            "dag_paused": True, "new_run_count": 1,
            "pause_method": "@once permits one scheduler-created run; external controller pauses after success; no manual DAG trigger"}
        (OUT/"scheduled_run_database.json").write_text(json.dumps(receipt, indent=2))
        print("Scheduled acceptance and bounded schedule control passed", flush=True)
    finally:
        pause(True)


if __name__ == "__main__":
    main()
