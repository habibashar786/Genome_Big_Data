# Structural, ambiguous-variant and GTEx reconciliation — local review

This follow-up starts from release candidate `3bfd8ea`. It extends the isolated
fresh-source path; independent scientific acceptance and full-project release
acceptance remain open.

## Implemented evidence rules

ClinVar's original GeneID, HGNC_ID, Start and Stop are retained. Complete,
unique GeneID/HGNC_ID sets must agree through the fetched HGNC reference before
they can disambiguate a current gene. Conflicting stable IDs reject an otherwise
convenient symbol match. A stable target absent locally also blocks a conflicting
symbol. Current targets must match the source chromosome. Audit rows retain raw
IDs, decision, method, reference hash, reviewer and policy version. The automated
technical audit explicitly records `independent_scientific_review=false`.

Typed deletion, duplication, copy-number, inversion and indel intervals produce
**candidate overlaps only**, within the bounded 50–10,000,000 bp scope. Invalid,
short, long or wrong-build intervals have separate review statuses. Prose such
as “covers N genes” never supplies coordinates or gene assertions. Candidate
links are separate from the approved variant/gene bridge and receive no quality
credit. The denominator still includes every source variant; 1% warning and 5%
failure thresholds remain unchanged.

Coordinates follow [NCBI's ClinVar downloads](https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/)
and [Ensembl's 1-based inclusive convention](https://static.ensembl.org/info/docs/api/general_instructions.html).
The new source queries exact absent GTEx stable IDs through the official
[Ensembl archive endpoint](https://rest.ensembl.org/). Retired IDs, current IDs
absent locally, possible replacements, reference conflicts and batch omissions
remain distinct. A possible replacement, even score 1.0, does not establish
expression equivalence and never automatically remaps measured expression.

## Retained acquisition failures and retry behavior

The scheduler-created fresh v3 run fetched the seven primary/reference sources,
but archive acquisition failed on all three attempts: one 250-ID request returned
only 221 records. The strict completeness rejection, two retry alerts, terminal
failure alert and paused schedule are retained. The connector now records batch
omissions as explicitly unverified, with no not-found or retirement assertion.
Duplicate, unexpected or malformed records still fail.

Fresh v4 exhausted three attempts with upstream HTTP 500/read-timeout errors. Its terminal scheduler receipt
and alerts are retained separately. A bounded fallback splits a failing large
request into at most five requests of 50 IDs. Failure of a small request still
aborts acquisition; HTTP failures cannot become omitted-ID classifications.
The final v5 archive acquisition used seven successful 250-or-smaller requests
on its first task attempt; the smaller-batch fallback was regression-tested but
was not exercised by that successful run.

## Verification and current outcome

| Check / measurement | Verified result |
| --- | --- |
| Final Python/Spark suite | 170 passed; one existing SQLAlchemy warning |
| Final DAG suite | 14 passed; existing Airflow deprecation warnings |
| Frontend / serving / RSEM | 36 / 9 / 14 passed; existing optional-canvas warning |
| Focused Ruff / Airflow pip check | Passed |
| Fresh acquisitions | All eight succeeded, first attempt in v5 |
| Successful / failed / upstream-blocked tasks | 13 / 1 / 4 of 18 |
| Variants / approved bridge links / audited tokens | 49,981 / 48,227 / 51,985 |
| Complete / incomplete variants | 47,072 / 2,909 (5.820212%) |
| Additional complete variants versus v2 | 28: 27 ambiguous-symbol cases and one unresolved-symbol case |
| Unique technical reference mappings | 19 (12 previous HGNC and seven additional stable-ID mappings) |
| Scalar gene-key nulls | 3,074, including deliberately unset multi-token scalar keys |
| Typed variants with interval review | 10,345 |
| Eligible / short / oversized intervals | 3,064 / 6,944 / 337 |
| Coordinate candidate links / variants with candidates | 179,505 / 3,059; zero quality credit |
| GTEx archive classifications | 772 single possible replacements; 26 multiple; 742 retired without replacement; 44 unreturned |
| Expression replacements applied | Zero; all 1,584 remain pending review |

**The fresh pipeline remains failed at the unchanged 5% variant quality gate.**
The previous complete-link result was 2,937/49,981 (5.88%); the new result is
2,909/49,981 (5.82%). Approved bridges and scalar-null counts remain different
representations. Token-level methods retain 2,432 non-gene annotations, 1,299
unresolved symbols, 24 ambiguous current symbols and one chromosome conflict.
The run exercised consistent stable identifiers; conflict rejection is covered
by regression tests rather than a claimed live conflict case.

Analytics, training, tracking and final pipeline verification were upstream-blocked.
No fresh-v5 MLflow experiment/run or model was created. The independent read-only
post-run audit verified exact bridge coverage and confirmed code, serving data
and committed Bronze hashes unchanged. This audit does not claim the blocked
DAG verification task ran. All nine local acceptance/drill DAG identities remain
paused, including prior fresh runs. The real quality failure produced one durable
local failure alert. Earlier v3/v4 retry/failure events remain retained; external
notification, acknowledgement and escalation are still unaccepted.

Existing TPM/RSEM inference inputs retain probabilities 0.36 and 0.5618, and the
preview model hash remains `6fcf74933dbd3a7f1859b055ebc34b0ab9e29054bc2faee2f78daec09f4f0488`.
No new data or reconciliation tables were applied to serving.

Evidence: [summary](evidence/structural_gtex_20261023/validation_summary.json),
[audit counts and mappings](evidence/structural_gtex_20261023/reconciliation_audit.json),
[quality report](evidence/structural_gtex_20261023/quality_report.json),
[scheduler receipt](evidence/structural_gtex_20261023/scheduled_run_database.json),
[archive receipt](evidence/structural_gtex_20261023/archive_reference_receipt.json),
[isolation hashes](evidence/structural_gtex_20261023/isolation_hash_verification.json),
and [paused schedules](evidence/structural_gtex_20261023/final_dag_states.json).

```powershell
# Read the retained terminal v5 run; does not resume or trigger execution.
.venv-win/Scripts/python.exe scripts/run_fresh_acceptance.py --inspect
docker exec genomeflow-acceptance-airflow-local-1 python /opt/airflow/project/scripts/audit_structural_gtex.py --run-id "scheduled__2026-10-23T00:00:00+00:00"
.venv-win/Scripts/python.exe scripts/check_local_alerts.py --dag-id genomeflow_local_fresh_daily_v5
```


## Remaining acceptance work

This report retains `feb77ac`/v5 evidence. The current helpers select v6; use the
retained JSON above for historical inspection. See the [identifier follow-up](variant_identifier_review.md)
for subsequent NCBI entity review and fresh acceptance.

1. Complete authoritative reconciliation and independent review of unresolved
   variant annotations, ambiguous stable identifiers and structural relationships.
   Coordinate overlap alone cannot authorize a gene assignment. Preserve failed
   snapshots and the all-source denominator while reviewing biological applicability.
2. Complete release-aligned GTEx review, including unreturned/retired IDs and
   replacement equivalence. No expression substitutions have been applied.
3. Pass fresh quality, analytics, training, MLflow artifact verification and final
   isolation checks before resuming daily execution. Verify bridge-aware API/UI
   consumers and a reviewed database migration before promoting new outputs.
4. Finish multi-day soak, restart/missed-run and retention/capacity checks, alert
   acknowledgement/escalation and spool recovery; coordinated Airflow, MLflow,
   database, artifact and Kafka recovery, and a clean-host rebuild.
5. Complete locked held-out study/scientific/callability/time-to-event review,
   second-browser/native-screen-reader and independent product acceptance, and
   remaining L04–L14/V2 scope. Public cheapest-cloud deployment follows complete
   local acceptance.

The SQL file is a bootstrap schema update, not an executed migration. Raw source
files, full HGNC/archive responses, datasets and models remain in local storage.
The Git candidate contains source, bounded audit summaries and retained checks.
No model promotion, push, merge or cloud deployment is part of this update.
