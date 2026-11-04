# Local Linux Spark and subject-level ML review

Date: 2026-10-21. This continues the local release review. It does not approve
public deployment, model promotion or full multi-omic scientific acceptance.

## Runtime and input contract

`Dockerfile.pipeline` and `compose.pipeline.yml` provide an opt-in Linux validation
service on the existing Compose network. Java 17 and PySpark 3.5.9 replace the
Windows Hadoop-native dependency. Spark uses configurable `SPARK_MASTER`, with
`local[2]` for the bounded laptop run. There is no host winutils download or
replacement of the running Airflow services. The image currently targets amd64.

The project is mounted read-only. Only ignored `.tools/` and the dedicated safe
evidence folder are writable. Serving data and the existing served model remain
untouched. Build the API image first when creating this runtime from scratch:
the validation Dockerfile layers on the local `genomeflow-api:latest` image.
Resolved Python versions and Java build are retained in `runtime_freeze.txt` and
`runtime_versions.json`. MLflow's PyArrow requirement resolves to 25.0.1 in this
validation image, whereas the API lock uses 26.0.0; those environments are not
claimed to be byte-identical. API smoke tests separately verify the serving image.

Two explicit ML contracts now exist:

- `multiomic` remains the default. It requires observed patient-linked expression
  for the selected panel. Tissue-level GTEx cannot satisfy it; an explicit error
  replaces the previous imputer shape failure. This scope remains open until a
  suitable subject-linked source and its terms/identity contract are validated.
- `clinical_mutation` is explicitly selected in the local validation override.
  It uses observed age and subject-linked mutation records, with no expression
  columns or tissue-to-patient substitution. This is an additional bounded
  research profile, not removal or completion of multi-omic scope.

The loader joins Gold mutation gene keys to `dim_gene` with a many-to-one check.
Feature construction requires unique subject identity and observed labels in
both classes. Missing/unknown outcomes are excluded and counted, never randomized
or treated as living. Gold `age` is mapped explicitly and recorded. Imputation
fits inside each cross-validation training pipeline, not across the entire cohort.
Input profiles, exclusion counts, limitations and Gold file hashes are retained
in model metadata/manifest. Models remain `research_only_not_promoted`.

SHAP and LIME use the same fitted preprocessing as inference. Global SHAP reads
the recorded training background if input is omitted and fails explicitly on a
method error; random background/MDI substitutions are no longer labelled SHAP.

## Commands

```powershell
New-Item -ItemType Directory -Force docs/project_management/evidence/spark_ml_20261021
docker compose -f docker-compose.yml -f compose.pipeline.yml build pipeline
docker compose -f docker-compose.yml -f compose.pipeline.yml run --rm --no-deps -e GENOMEFLOW_DRILL_NAME=spark-ml-20261021-release pipeline python scripts/local_pipeline_recovery.py
docker compose -f docker-compose.yml -f compose.pipeline.yml run --rm --no-deps pipeline python -m pytest tests --ignore=tests/test_dags.py -q -o cache_dir=.tools/pytest-linux-cache --basetemp=.tools/pytest-linux-spark-ml-release --junitxml=docs/project_management/evidence/spark_ml_20261021/python_suite.xml
docker compose -f docker-compose.yml -f compose.pipeline.yml run --rm --no-deps pipeline python scripts/local_kafka_client_check.py
```

Each replay destination must be new; no restore destination is overwritten.
The replay uses the existing September 24 Bronze inputs, without upstream
network ingestion. It checks file recovery, all five Silver promotions, Gold,
actual Spark analytics, DQ, all eight views, training, inference and local XAI.
Full-data GTEx per-sample scale and a live scheduled Airflow DAG are separate
acceptance gates. DAG assertions run in the actual Airflow container because
Airflow is deliberately absent from the validation image's dependency set.

## Verified results

- All 11 replay stages pass. Source hash stayed identical during the final run;
  all live data/model files also retain their starting hashes. The complete file
  backup/restore and corruption-detection drill passed again for 97 files.
- Five Silver sources and nine Gold tables rebuilt. Spark read 299,936 ClinVar
  rows and wrote 12,935 aggregate rows; summed counts reconcile exactly. This
  actual Spark stage took 28.501 seconds, including local JVM startup and writes.
- All eight analytics views materialized in 20.271 seconds. DQ has no hard
  failures, with the prior unresolved gene warnings still visible (variants
  4.67%, tissue expression 2.82%). These are not waived by model success.
- Real-data ML used 2,179 of 2,235 subjects and 13 clinical/mutation features;
  excluded 56 unknown/missing outcomes. No synthetic fallback or expression
  substitution. Out-of-fold ROC-AUC: **0.7425143479**. The mean per-fold AUC is
  a different statistic (about 0.7452); neither constitutes a held-out clinical
  evaluation or comparison proving improvement over the prior synthetic model.
- Saved-model inference works, and both local SHAP and LIME are available.
  The final manifest hashes model/evaluation/background/SHAP artifacts and Gold
  input files. Repeatability evidence compares two local runs with fixed seeds;
  see `repeatability.json`, not a claim of independent scientific replication.
- **110 Python tests pass**, including Spark, MLflow logging and contract
  regressions; all 10 DAG assertion functions pass in actual Compose Airflow.
  The test suite has one SQLAlchemy third-party deprecation warning.
- Actual Kafka Python transport/production handlers pass: three events produce
  two valid Bronze rows and one DLQ record; significance flip and saved state
  round-trip pass. This remains a bounded handler check, not a consumer crash test.
- API rebuild/deployment and nine serving smoke checks pass; seven platform
  connections healthy. The API still serves its existing unpromoted model;
  the newly trained research model stays isolated under ignored `.tools/`.
- Compose override validation and validation-image `pip check` pass. Changed
  Python code passes focused Ruff. The broader repository scan retains one
  pre-existing import-order finding in `api/routers/evidence.py`; full CI is
  therefore not claimed green.

Final images:

| Component | Image identity |
|---|---|
| Pipeline validation | `sha256:9093fbf6d55beec149de3612c51e0fd3bc03fd8c8cf50fc1caa655243dc69d38` |
| Serving API | `sha256:c215e8004d3a0fc41943c803b5af1486c6c437025d9176cedea7449916297647` |
| Frontend | `sha256:8a4447bfd4f5a5de8edb4c97d756491d55af73451f1dd9ba022527c0b35072dc` |

Receipts, final test XML/logs, safe training manifest, runtime versions and retained
failure attempts are in `evidence/spark_ml_20261021/`. One development replay
completed its stages but failed the source-stability guard during lint edits;
it is retained as `source_drift_attempt_receipt.json`, not counted as final pass.
The final successful run occurred after those edits. The first test failure
identified explicit `numpy.dtype` trust for locally trained imputer models; the
next exposed a test's artifact path outside its temporary directory. Both were
fixed before the final passing suite. No broad trust of arbitrary models was added.

## Remaining gates

Patient-linked expression and full multi-omic evaluation; study/subject identity,
assay coverage, source releases and unresolved cross-source gene reconciliation;
study-held-out/time-to-event evaluation and independent scientific review remain.
The outcome classifier is not a validated survival/prognostic model. Mutation
counts describe the ingested panel/records, not a complete genomic burden.

The production Airflow image still requires dependency-complete writable task
execution before claiming scheduled full-DAG success. Batch acceptance here is
the explicit local replay runner. Broker offsets/crash recovery, coordinated
MLflow artifact/metadata recovery, new-host restoration, soak/capacity/alerts,
second-browser, screen-reader and independent acceptance also remain open.
The repository-wide import-order finding remains a CI cleanup gap. Source
`AGE` timing semantics and mutation assay coverage still need research review.
Remaining V2/E-track product/research work is not closed by these runtime checks.
