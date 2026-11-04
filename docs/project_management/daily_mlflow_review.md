# Daily Airflow and MLflow local release review

2026-10-22, Asia/Riyadh. Review candidate after `7384e45`; full-project acceptance remains open.

**Update 2026-10-23:** cached v1 execution has been paused during fresh-source migration.
The fresh daily acceptance fetched all sources but failed its unchanged ClinVar
quality gate; both daily schedules are paused. See the [current review](fresh_ingestion_review.md).
The enabled cadence and October 23 next-run statement below describe the earlier baseline.

## Delivered and running

The isolated local Airflow instance now runs `genomeflow_local_multiomic_daily_v1` daily at **00:00 UTC / 03:00 Riyadh**. It remains enabled after its verified scheduler-created run. `catchup=False`, one active run and one active task prevent backlog and overlapping execution. The explicit daily data-interval timetable processes the completed UTC day. The next persisted execution is **2026-10-23 00:00 UTC**, covering October 22–23. The host and Docker must remain running; missed intervals are not backfilled automatically.

Nine tasks perform isolated preparation, Silver, Gold, Spark, quality, analytics, training, required MLflow tracking and final provenance verification. Each Airflow run uses its own directory under `.tools/airflow-daily-20261022-v1/runs`. Existing @once DAGs remain paused. Daily work replays the retained five-source Bronze plus cached patient-linked RSEM/mutation snapshot; it does not claim to refresh external sources daily.

The required tracking task records Airflow DAG/run identity, source hash, parent release, RSEM profile, training parameters and persisted OOF metrics. It uploads the exact joblib model, metadata, evaluation, background, SHAP summary and manifest to the local MLflow server, then downloads all six and compares SHA-256 values. These are archived research artifacts, not a promoted/registered serving model. The older optional inline training logger remains disabled for this DAG because the dedicated tracking task supplies a required success gate.

The new `genomeflow-local-daily-v1` experiment uses MLflow's HTTP artifact proxy. Existing experiments retain their artifact locations. Server host validation permits only localhost, loopback and the exact `mlflow:5000` Compose host; an untrusted Host header still receives 403. The service remains bound to 127.0.0.1:5000.

## Acceptance results

| Check | Verified result |
| --- | --- |
| Scheduler-created run | `scheduled__2026-10-22T00:00:00+00:00`, type `scheduled`, all nine tasks successful |
| Actual data interval | 2026-10-21 00:00 through 2026-10-22 00:00 UTC |
| Required tracking | MLflow run `3e2921b8108d429b904eb03462c35b07`, experiment 2, FINISHED |
| Artifact persistence | Six artifacts uploaded/downloaded with matching hashes |
| Tracking retry | Attempts 1 and 2 failed with host-header 403; attempt 3 recovered after configuration correction |
| Replay identity | Replayed tracking against the real server reused the same run; server still reports one experiment run |
| Training | 1,742 subjects, 24 features, RSEM normalized, OOF ROC-AUC 0.7084646394368501 |
| Model SHA-256 | `6fcf74933dbd3a7f1859b055ebc34b0ab9e29054bc2faee2f78daec09f4f0488` |
| Python/Spark tests | 134 passed, including outage recovery, artifact corruption and retry identity |
| DAG/timetable tests | 12 passed, including consecutive daily interval calculation |
| Frontend tests | 36 passed |
| Serving / RSEM / host checks | 9 / 14 / 3 passed |
| Airflow dependency check / focused Ruff | Passed |
| Source, live serving data and cached run inputs | Unchanged during the scheduled run |

The failure evidence is retained in `tracking_retry_history.json`. No task was manually marked successful, no manual DAG run was triggered and no run history was deleted. Recovery occurred through the configured Airflow retry. After completion, a separate tracking replay verified identity reuse without retraining. The source code was fixed before the run; the host allowlist correction changed service configuration during retry. Exact runtime images and installed Airflow dependencies are retained with the evidence.

The initial completed interval and timetable assertions verify daily scheduling configuration; they do not prove multiple days of wall-clock operation. SQLAlchemy and Airflow deprecation warnings and the frontend optional-canvas warning remain in the test logs. Existing TPM and RSEM serving probabilities remain 0.36 and 0.5618 for their respective acceptance inputs. Neither served model was replaced or promoted.

## Operating locally

```powershell
docker compose -f docker-compose.yml -f compose.rsem.yml up -d --no-deps --no-build --wait mlflow
docker compose -f compose.airflow-local.yml build
docker compose -f compose.airflow-local.yml up -d --no-build
# The acceptance controller is single-use for a fresh identity; do not rerun it over history.
.venv-win/Scripts/python.exe scripts/run_daily_acceptance.py
# Pause/resume the retained daily schedule when needed:
docker compose -f compose.airflow-local.yml exec -T airflow-local airflow dags pause genomeflow_local_multiomic_daily_v1
docker compose -f compose.airflow-local.yml exec -T airflow-local airflow dags unpause genomeflow_local_multiomic_daily_v1
```

Airflow: http://localhost:8081. MLflow experiment: http://localhost:5000/#/experiments/2.
The existing local cache and databases are prerequisites. Git contains code and safe receipts, not source datasets, trained models, volumes or credentials. A new-host rebuild still needs validated cache/artifact restoration or ingestion. Daily output retention is not automated; disk growth needs a policy before long-running/public operation. Tracking gets two retries at 30-second intervals; three consecutive failed DAG runs pause the daily DAG. External alert delivery is not implemented.

## Remaining acceptance gaps and next order

1. Observe multiple real daily executions, restart/resume behavior, storage growth and capacity; implement retention and actionable alert delivery. Extend failure drills beyond the verified host rejection and unit-tested upload outage/corruption cases.
2. Implement fresh-source daily acquisition with release reconciliation, source API budgets, retry/idempotency and versioned input manifests. Current execution is cached-source replay.
3. Coordinate Airflow metadata, MLflow database/artifact and pipeline-data backup/recovery; complete Kafka crash/offset recovery and new-host rebuild.
4. Complete independent scientific/source/callability review, held-out study evaluation, normalization/case-mix assessment and time-to-event scope. Model outputs remain exploratory observed-outcome classifications.
5. Second-browser/native screen-reader and independent product acceptance, the pre-existing repository import-order finding, and remaining L04–L14/V2 scope. Public cloud selection/deployment follows complete local acceptance.

See [validation summary](evidence/daily_mlflow_20261022/validation_summary.json), [scheduler receipt](evidence/daily_mlflow_20261022/scheduled_run_database.json), [MLflow readback](evidence/daily_mlflow_20261022/mlflow_server_readback.json) and [next schedule](evidence/daily_mlflow_20261022/next_schedule.json). No push, merge, cloud deployment or model promotion occurred.
