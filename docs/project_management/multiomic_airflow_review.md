# Patient-linked multi-omic training and local Airflow execution

Review date: 2026-10-22 (Asia/Riyadh). Evidence timestamps use UTC. The evidence
folder retains the 20261021 session identifier for continuity.

## Source and cohort contract

The new connector retrieves the fixed 11-gene panel from the three existing
TCGA PanCancer Atlas studies (BRCA, LUAD and GBM). It uses the continuous
`*_rna_seq_v2_mrna` molecular profiles, whose API metadata explicitly identifies
batch-normalized RSEM. These measurements are not TPM or z-scores. The API and
sample-linkage contract is documented by [cBioPortal](https://docs.cbioportal.org/web-api-and-clients/);
the [FAQ](https://docs.cbioportal.org/user-guide/faq/) describes expression processing
and attribution requirements. Each study's Datahub LICENSE file was retrieved
and hashed. Local research is the implementation boundary; external data
redistribution remains unapproved and needs a release-specific terms decision.

Raw API responses, public de-identified sample/patient IDs, feature matrices and
trained models remain under ignored `.tools/`. Git retains safe counts, profile
metadata, retrieval timestamps, license URLs and hashes. No protected genotype
data or credentials are involved in this connector.

- Gold subjects now use `(study_id, patientId)` identity, with study-scoped joins
  for mutation and clinical observations. Cross-study patient-ID collision tests
  prevent accidental merging or multiplicative joins.
- Expression sample IDs are validated against the authoritative sample API's
  patient mapping. One sequenced primary-tumour sample per study/patient is
  selected by lexical sample ID order; different samples are never averaged.
- Mutations are fetched for the same 11-gene panel and matched to that exact
  selected RNA sample, with patient identity checked again. The legacy mutation
  panel is not assumed to cover newly added genes. A sequenced flag is not proof
  of complete per-base callability; this limitation remains for research review.
- Subject-linked Gold expression/mutation facts are separate from GTEx tissue
  expression and the legacy fact tables. ML prefers these matched subject facts
  when present. RSEM features use `expr_rsem_*` names and explicit units.
- Training excludes unknown outcomes and patients lacking a complete eligible
  expression panel, recording counts. It does not insert random labels, tissue
  values or synthetic patient expression. Imputation remains inside CV folds.

The new registry source appears in Data Atlas as registered but unavailable in
the serving Silver lake, because the research cache/outputs remain isolated.
Serving smoke checks require the original four core sources to stay available
and report additional registry sources explicitly. The new research model is
not substituted into the existing API or UI.

## Scheduled execution

`Dockerfile.airflow-local` supplies Java 17, Spark 3.5.9, SHAP/LIME and the existing
Airflow 3.3.2 runtime. `compose.airflow-local.yml` creates an isolated all-in-one
local instance at `http://localhost:8081` using a separate PostgreSQL metadata
database, `genomeflow_acceptance_20261021`. It does not replace the original
Airflow services. Image dependency resolution passes `pip check` and its exact
versions are retained in the evidence folder. This local image targets amd64.

The acceptance DAG has eight actual tasks:

`prepare cached Bronze → five Silver promotions → Gold plus matched subject facts → Spark → quality gate → eight analytics views → multi-omic training/XAI → verification`

Outputs are isolated by run ID. Project/serving-data mounts are read-only; only
ignored run storage, Airflow home/logs and safe evidence paths are writable.
The verification task checks pipeline-source, original serving-data and cached
input hashes before accepting the result.

The final DAG `genomeflow_local_multiomic_once` uses Airflow's `@once` timetable
and starts paused. The external control harness unpauses it, observes one real
**scheduler-created** run, verifies all eight task states and then pauses it.
It never invokes a manual DAG trigger or changes task/DagRun states to success.
This verifies scheduled execution, not an unattended daily operational cadence.

Development attempts are retained. Task-side pause administration failed in an
initial run; a later cron run completed, but callback timing allowed another
run to start. A source-stability guard then rejected a development run during
the control refinement. Those are not final passes. The final single-run
timetable removes the recurring-creation race and does not depend on a callback.

## Acceptance results

| Check | Result |
|---|---|
| Public cohort retrieval | 19,272 RSEM observations and 2,250 panel mutation records across three named studies; response/terms hashes retained |
| Selected patient-linked facts | 19,173 expression observations for 1,743 sequenced primary-tumour samples; 1,870 mutation records matched to the same RNA samples; no unmatched clinical subject rows |
| Exclusions | 99 non-primary/unsequenced expression rows; model excludes 56 unknown outcomes and 437 labelled patients without a complete eligible expression panel |
| Full supported multi-omic profile | 1,742 subjects; 24 observed clinical, mutation and RSEM features; zero unresolved mutation gene keys; no synthetic fallback |
| Real scheduled execution | `genomeflow_local_multiomic_once`, run `scheduled__2026-10-21T00:00:00+00:00`; database records `run_type=scheduled`, `state=success`, eight successful tasks |
| Schedule control | Exactly one new run under the final identity; both acceptance DAGs paused; no running/queued acceptance runs remain |
| Pipeline outputs | Five original Silver promotions, nine core Gold tables plus two matched subject facts, actual Spark count reconciliation, DQ and eight analytics views complete |
| Quality | No hard DQ failure; existing unresolved tissue-expression/variant gene warnings remain visible |
| Model evaluation | OOF ROC-AUC **0.7084646394**; research only and not promoted; not comparable as an improvement claim over the different clinical-only cohort |
| Inference/XAI | Saved-model inference, global SHAP and local SHAP/LIME work; model bytes and OOF predictions match the same-input Airflow-runtime preflight exactly |
| Source/data guards | Scheduled receipt confirms unchanged monitored pipeline source, serving data and cached inputs |
| Regression tests | **115 Python/Spark tests pass**, 10 original DAG assertions pass, and the final eight-task schedule executes successfully; one third-party deprecation warning |
| Serving | Nine proxy/API/inference smoke checks pass; seven original platform connections healthy; original served model retained |
| Dependencies/lint | Airflow image `pip check` and focused changed-file Ruff pass; broader repository retains one pre-existing import-order finding |

The final logical date above is the `@once` start date, not the execution time.
Actual UTC start/end timestamps and task attempts are in
`evidence/multiomic_airflow_20261021/scheduled_run_database.json`. Raw/source data,
model files, Airflow home/password files and task logs stay outside Git under
ignored `.tools/`. Safe receipts, training manifest, exact runtime package freeze,
test XML and controller logs form the review packet.

Final images:

- Isolated Airflow: `sha256:fdd336f8bfdc4af5026fe5bf5cd735db454218f9e5965a763bcf23b07394f53d`
- API: `sha256:be7a17bfe0ba3a7bfe34a2043d3e74bd2d63a8acadceb2f1142b119318edc4b4`
- Frontend: `sha256:8a4447bfd4f5a5de8edb4c97d756491d55af73451f1dd9ba022527c0b35072dc`

## Commands and retained state

```powershell
docker compose -f compose.airflow-local.yml build
# First initialization only, after confirming the name is unused:
docker compose exec -T postgres createdb -U airflow genomeflow_acceptance_20261021
docker compose -f compose.airflow-local.yml up -d --no-build
.venv-win/Scripts/python.exe scripts/run_scheduled_acceptance.py
```

Source ingestion uses `fetch_patient_expression(Path('.tools/patient-expression-20261022-v2'))`
from `data_ingestion.patient_expression`. The destination must be new. Raw cache
and source manifest are immutable inputs to the scheduled run, not live network
fetches on every timer. The five original sources replay their existing September
24 Bronze, whereas patient expression/mutations were retrieved in this session.
Cross-release compatibility remains a scientific review requirement.

The accepted `@once` run and its metadata are retained. Another independently
scheduled proof requires a fresh versioned DAG identity/logical start and run
namespace; do not delete history, overwrite output directories or rerun the
single-use harness expecting a fresh automatic run under the same identity.

## Remaining acceptance gaps

Study-held-out and time-to-event evaluation, cancer-type/case-mix confounding,
per-gene assay callability, reference/source release reconciliation and independent
scientific approval remain open. A full multi-omic engineering run does not
promote the outcome classifier or establish clinical prognosis.

Update 2026-10-22: [RSEM API/UI integration](rsem_api_ui_review.md) now exposes this
artifact as an explicit local research preview with a complete-panel unit contract.
The default model remains unchanged and neither model is promoted. Live MLflow
logging of the new scheduled experiment is disabled; local artifacts/manifests
are retained, and isolated MLflow logging regression tests pass.

Daily live-source ingestion, retry/outage scheduling, alert delivery, longer soak
and measured capacity, coordinated database/artifact/broker recovery, new-host
rebuild, second browser, native screen reader, broader UI states and independent
acceptance remain. The known pre-existing import-order finding in
`api/routers/evidence.py` is still a CI gap. Remaining V2/E-track product and
research scope is not closed. No cloud deployment, publication, push or merge.
