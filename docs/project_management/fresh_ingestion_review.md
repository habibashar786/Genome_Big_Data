# Fresh-source daily ingestion and local retry/alert review

2026-10-23, Asia/Riyadh. Local review candidate after `813cdc8`. **Fresh acquisition and retry/alert checks passed; full pipeline acceptance failed at its existing quality gate. Both daily schedules are paused.**

**Update 2026-10-23:** the [audited reconciliation review](gene_reconciliation_review.md)
now records a separate fresh v2 run with an HGNC reference, explicit multi-gene
bridge and 5.88% unresolved complete-link rate. It remains quality-blocked and
paused. The v1 counts and 6.19% scalar-null result below remain historical evidence.

## Verified execution and outcome

The scheduler created `scheduled__2026-10-23T00:00:00+00:00` for `genomeflow_local_fresh_daily_v1`, covering the completed October 22–23 UTC interval. The run fetched all six source collections from live endpoints, published complete snapshots atomically and verified per-file hashes before Silver promotion. It uses an isolated namespace under `.tools/airflow-fresh-20261023-v1/runs`; the retained cached-source dataset was not copied into this run.

| Fresh collection | Downloaded records | Local scope |
| --- | ---: | --- |
| Ensembl | 78,733 | Gene reference on configured main chromosomes |
| ClinVar | 50,000 | First bounded GRCh38 rows from current bulk file |
| cBioPortal clinical | 71,571 | Configured three TCGA studies, patient attribute rows |
| cBioPortal mutations | 2,250 | Configured three studies, 11-gene driver panel |
| GTEx | 56,200 | v8 gene tissue-median matrix; records are genes, not patients |
| Patient-linked RSEM | 19,272 | Three studies, 11 genes, same-sample mutation/linkage checks |

Live retrieval succeeded for every source. Preparation, six ingestion tasks, source sealing, Silver, Gold and Spark all passed: **11 successful tasks**. The quality task failed, correctly blocking analytics, training, tracking and final pipeline verification. There was no fresh MLflow experiment/run, retraining or model promotion. The original serving data and pinned TPM/RSEM models remain unchanged; post-run serving checks confirm their accepted probabilities (0.36 and 0.5618 for their respective inputs).

The run reached its terminal failed state at 09:55:22 UTC. Its failure, all task states, input hashes and local quality alert are retained. The controller pauses on failure. The cached v1 daily DAG was paused during migration and remains paused; the fresh daily DAG is also paused. There is currently **no active daily local pipeline**. The configured cadence remains 00:00 UTC / 03:00 Riyadh, ready for a reviewed rerun after the blocker is resolved.

## Quality blocker and reconciliation evidence

Of 49,981 ClinVar Silver rows, **3,093 (6.1884%, reported as 6.19%)** have unresolved gene keys. This exceeds the unchanged **5% hard failure threshold**. The audit includes 625 rows with semicolon-separated multi-symbol values, 111 with a dash placeholder, structural-variant descriptions such as “covers N genes,” and unresolved symbols such as `SACK1H`. These cases require distinct decisions about multi-gene variant representation, absent-gene observations and versioned identifier cross-references. A single arbitrary alias or first-gene choice would lose meaning. No rows were silently removed and no aliases were applied to pass the gate.

GTEx has **1,584/56,200 Ensembl IDs (2.8185%)** absent from the new reference, producing a warning. Fresh retrieval timestamps establish when bytes were obtained; they do not establish equivalence between Ensembl releases, ClinVar annotation releases, GTEx v8 and TCGA study releases. Independent release/build/callability review remains required. The bounded ClinVar prefix is an engineering sample and is not a representative variant population.

The next implementation step is an auditable identifier reconciliation workflow: classify structural/multi-gene and unknown-gene cases, add versioned approved cross-reference evidence and an explicit variant-to-gene relationship policy, test the changed schema/quality semantics, then rerun the retained snapshot through the quality gate. Preserve raw source bytes and the present failed run. Changing the threshold, overwriting history or blindly aliasing symbols is not an acceptance result.

## Retry and local alert acceptance

Each ingestion task has two Airflow retries with exponential backoff, capped at two minutes between task retries; individual connectors retain bounded request retries/timeouts. Source acquisition writes into a new attempt directory, then renames into the run's Bronze tree only after success. A committed retry checks the stored hashes and reuses that same snapshot. Partial attempts are retained separately and are never treated as a complete source. The fresh-run source manifest is included as an extra MLflow artifact when a future run reaches tracking.

A separate scheduler-created `genomeflow_local_retry_alert_once_v1` drill verified actual callbacks. The transient task failed once and succeeded on its second attempt; the permanent task failed twice, producing the expected failed DAG state. Four events were read back: transient retry/recovery and permanent retry/failure. The real fresh-run quality failure produced a fifth local event. Event identities deduplicate repeated callbacks, and payloads retain error types rather than arbitrary exception messages. The drill is paused and its history remains intact.

Alerts are durable JSON files under `.tools/fresh-local-alerts-v1`, inspected with `scripts/check_local_alerts.py`. This acceptance covers local file delivery and consumer readback. Email, Slack, paging, acknowledgement/escalation and crash recovery of the spool remain open; no external messages were sent.

## Regression checks

| Check | Result |
| --- | --- |
| Full Python/Spark suite | 142 passed; one existing SQLAlchemy deprecation warning |
| Focused DAG/snapshot/tracking checks | 27 passed, including 14 DAG assertions (overlaps full Python suite) |
| Frontend suite | 36 passed; existing optional-canvas warning |
| Serving regression | 9 passed |
| RSEM API acceptance | 14 passed |
| Local scheduler retry/alert drill | Passed, with expected failed terminal drill state |
| Airflow dependency check / focused Ruff | Passed |
| Source code, live serving data and committed fresh snapshots unchanged during run | Verified by hashes |
| Full fresh pipeline | Failed at quality; 11 success, 1 failed, 4 upstream-blocked |

New DAG discovery initially exceeded the controller's 180-second creation bound. That attempt created no run. Restarting the isolated scheduler refreshed its file inventory; the subsequent scheduler-created run is the only fresh daily run. The initial timeout is retained. Airflow discovery must be confirmed before running a new single-use acceptance controller.

## Local operation and remaining gaps

```powershell
# Inspect retained terminal evidence without triggering a run:
.venv-win/Scripts/python.exe scripts/run_fresh_acceptance.py --inspect
.venv-win/Scripts/python.exe scripts/check_local_alerts.py --dag-id genomeflow_local_fresh_daily_v1
# A fresh acceptance identity must have no history before using the single-use controller.
# Keep this identity paused until quality reconciliation is reviewed.
docker compose -f compose.airflow-local.yml exec -T airflow-local airflow dags pause genomeflow_local_fresh_daily_v1
```

1. Resolve the ClinVar quality blocker with explicit multi-gene/unknown-gene modelling and versioned cross-references; reconcile GTEx IDs and rerun quality, training and seven-artifact MLflow verification on fresh data.
2. Verify several real daily cycles, restart/missed-run behavior, broader live-source outages/rate limits and API budget controls. Add retention, capacity measurements and alert acknowledgement/escalation/spool recovery.
3. Complete coordinated pipeline/Airflow/MLflow/database/artifact recovery, Kafka crash/offset recovery and a new-host rebuild. Git includes source and safe receipts; datasets and volumes remain local prerequisites.
4. Complete scientific/callability, locked held-out study, normalization/case-mix and time-to-event review; second-browser/native screen-reader and independent product acceptance; existing import-order cleanup and remaining L04–L14/V2 scope.
5. Resume daily execution after reviewed quality acceptance. Cheapest-cloud selection and public deployment follow complete local scope acceptance.

Evidence: [summary](evidence/fresh_ingestion_20261023/validation_summary.json), [fresh source manifest](evidence/fresh_ingestion_20261023/fresh_source_manifest.json), [scheduler result](evidence/fresh_ingestion_20261023/scheduled_run_database.json), [quality report](evidence/fresh_ingestion_20261023/quality_report.json), [identifier audit](evidence/fresh_ingestion_20261023/identifier_reconciliation.json), [retry/alert drill](evidence/fresh_ingestion_20261023/retry_alert_drill.json), and [final schedules](evidence/fresh_ingestion_20261023/final_schedule_state.json). No push, merge or cloud deployment occurred. This is a review candidate, not an accepted release.
