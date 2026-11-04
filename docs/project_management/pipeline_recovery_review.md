# Local pipeline and recovery drill

Date: 2026-10-21. Result: **partial engineering verification; full acceptance open**.
See [release baseline](release_baseline_review.md) for results and ordered gaps.

## Reproduction

Use the project Python 3.12 environment with its installed requirements. Configure
portable Java 17 and both Spark Python variables for Windows. The first sandboxed
attempts stalled without results; process/network-enabled runs were used for the
actual evidence. Windows Spark subsequently failed on missing Hadoop native code.

```powershell
$env:JAVA_HOME=(Get-ChildItem .tools/temurin17 -Directory | Select-Object -First 1).FullName
$env:PATH="$env:JAVA_HOME\bin;$env:PATH"
$env:PYSPARK_PYTHON=(Resolve-Path .venv-win/Scripts/python.exe).Path
$env:PYSPARK_DRIVER_PYTHON=$env:PYSPARK_PYTHON
$env:PYTHONPATH=(Get-Location).Path
$env:GENOMEFLOW_DRILL_NAME='pipeline-recovery-20261021-2'
.venv-win/Scripts/python.exe scripts/local_pipeline_recovery.py
```

The retained actual attempt is `evidence/pipeline_recovery_20261021/spark_attempt.txt`.
The final diagnostic replay used a new destination `pipeline-recovery-20261021-3`
and `GENOMEFLOW_SKIP_KNOWN_SPARK_FAILURE=true`. This explicit skip is recorded as
blocked, never passed. Downstream checks are diagnostics after the blocked stage,
not a successful orchestrated DAG run. No fresh source data was downloaded.

```powershell
.venv-win/Scripts/python.exe scripts/local_postgres_recovery.py
$env:PYTHONPATH=(Get-Location).Path
.venv-win/Scripts/python.exe scripts/local_kafka_acceptance.py
$env:MLFLOW_ENABLED='false'
.venv-win/Scripts/python.exe -m pytest tests --ignore=tests/test_dags.py --ignore=tests/test_spark_clinvar_analytics.py --ignore=tests/test_spark_gtex_melt.py -q
.venv-win/Scripts/python.exe -m pytest tests/test_analytics_views.py tests/test_ml_pipeline.py -q --basetemp=.tools/pytest-pipeline-focused-2
docker compose build api
docker compose up -d --no-deps --no-build --wait --wait-timeout 120 api
$env:GENOMEFLOW_SMOKE_OUTPUT='docs/project_management/evidence/pipeline_recovery_20261021/serving_smoke.json'
.venv-win/Scripts/python.exe scripts/local_release_smoke.py
```

The scripts refuse existing restore destinations/databases. Use a fresh, explicit
drill name for another file replay. For PostgreSQL, change the bounded database
suffix in the script before repeating; do not overwrite the existing proof.
Kafka topics use unique suffixes and one-day record retention. Topic definitions
remain local. No running application topics/consumer groups were altered.

All 10 `test_*` functions in `tests/test_dags.py` were loaded with `importlib` and
executed inside `docker compose exec -T airflow-scheduler python -` (pytest is not
installed there). The retained `dag_checks.txt` records every assertion result.
This checks actual Airflow structure/imports, not task execution.

## Evidence boundaries

The file archive covers the complete existing local `data_lake`, including served
model artifacts and lineage, with byte equality checked before and after deliberate
corruption of a disposable restore. It is on the same host, not an off-host backup.
The DB snapshots use `pg_dump -Fc` and `pg_restore --exit-on-error`, checking table
counts against the dump TOC. This proves a logical restore and schema presence;
it is not exhaustive row-content reconciliation. Live Airflow kept writing, so
later live counts were not treated as snapshot-equality evidence.

The final replay receipt preserves the failed ML exception and blocked Spark
stage. Data-quality warnings and raw-backup hashes are retained. The serving
receipt tests the existing stored model; it does not imply the replay trained it.
MLflow tracking was disabled for diagnostic training, which failed before writing
a new model. No model was promoted and all live data hashes remained unchanged.
