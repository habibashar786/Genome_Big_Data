# Remaining variant identifiers and structural review — local acceptance

This review follows release candidate `feb77ac`. It adds current NCBI human
reference evidence to the isolated fresh-source path. Automated technical
classification does not constitute independent scientific acceptance.

## What changed

A ninth source fetches NCBI's current human `gene_info` reference. The retained
reference contains GeneID, exact Symbol, explicit dbXrefs, entity type and
chromosome. Exact human taxonomy 9606 is required; other taxonomy IDs in the
species-named download are excluded and counted. Its receipt records the upstream compressed hash, derived-reference
hash, retrieval time and upstream modification time. No synonym lookup or
numeric inference from a `LOC…` suffix is permitted. See [NCBI Gene help](https://www.ncbi.nlm.nih.gov/books/NBK3840/)
for current GeneID/symbol records and the distinction from historical IDs.

For pending tokens only, an exact unique NCBI symbol of a recognized gene type
can supply a gene link. Every explicit Ensembl target must exist in the current
local reference; exactly one must match the source chromosome and the current
symbol candidates, when applicable. Supplied GeneID/HGNC_ID must agree with the
NCBI record. Existing identifier or chromosome conflicts cannot be overridden.
Missing, malformed, ambiguous or cross-chromosome evidence stays pending.

Biological-region, other, unknown and unrecognized types receive applicability
review classifications instead of gene assignments. These annotations may still
have biological relevance; this process makes no clinical assertion about them.
All original annotations, fact rows and audit decisions are retained. New links
name the reference version, NCBI GeneID/type, technical reviewer and policy v3;
`independent_scientific_review=false` remains explicit.

Structural reviews now count unresolved and non-gene entity tokens and separate
identifier work from entity-applicability work. Even complete explicit gene links
leave the structural effect unreviewed. Interval overlaps remain separate
candidate relationships with zero quality credit. The 50–10,000,000 bp bounds,
all-variant denominator and 1%/5% quality thresholds remain unchanged. The SQL
changes describe a bootstrap schema; no existing database migration was applied.

## Retained source failure and retry evidence

Fresh v6 recovered Ensembl archive acquisition on its second attempt after a
503 response; the durable retry/recovery alerts are retained. The new NCBI guard
then rejected the species-named file on all three attempts because it contained
73 non-9606 records among 194,025 rows. This was an implementation assumption
caught by the identity check, not accepted source data. The failed run and paused
schedule remain preserved. The fix explicitly filters exact human taxonomy and
has a mixed-taxonomy download regression test. Fresh v7 uses a separate namespace
and scheduler-created run; it does not rewrite or reuse the failed run.

## Verified acceptance outcome

| Check / measurement | Verified result |
| --- | --- |
| Python/Spark suite | 189 passed; one existing SQLAlchemy warning |
| DAG checks | 14 passed; existing Airflow deprecation warnings |
| Frontend / serving / RSEM | 36 / 9 / 14 passed |
| Focused Ruff / Airflow pip check | Passed |
| Fresh source acquisitions | Nine sources, all successful in v7 |
| Successful / failed / upstream-blocked tasks | 14 / 1 / 4 of 19 |
| NCBI retained / excluded rows | 193,952 exact-human / 73 non-9606 |
| Newly approved NCBI gene-token links / unique mappings | 78 / 46 |
| Additional complete variants versus parent | 14 |
| Variants / bridge links / complete variants | 49,981 / 48,300 / 47,086 |
| Incomplete variants | 2,895 (5.792201%) |
| Structural reviews / overlap candidates | 10,345 / 179,505; zero quality credit |
| GTEx IDs still pending review | 1,584; no expression substitutions |

**The unchanged 5% quality gate still fails.** Parent `feb77ac` retained
2,909/49,981 incomplete variants (5.82%); the new fresh result is
2,895/49,981 (5.79%). New token links on partially
resolved variants do not make those variants complete. Scalar nulls remain a
separate representation (3,074); multi-token variants retain no preferred
scalar gene even when their explicit links are complete.

The pending variants have the following **disjoint technical triage**. These
buckets organize review work and do not approve biological applicability:

| Pending variant review bucket | Variants |
| --- | --- |
| descriptive or missing gene annotation | 2,431 |
| non gene entity applicability | 448 |
| gene identifier or target unestablished | 11 |
| identifier or chromosome conflict | 5 |

Even resolving all 16 identifier/chromosome triage cases would leave 2,879
variants incomplete (5.76%) under the current applicability
decisions. The next review must address authoritative descriptive annotations and
non-gene/structural applicability; no denominator exemption was introduced.

Structural review buckets are separate from the pending-only variant triage:

| Structural review bucket | Variants |
| --- | --- |
| explicit gene links complete; structural effect unreviewed | 7,598 |
| unresolved identifiers and structural effect | 2,339 |
| non gene entity applicability and structural effect | 408 |

The real quality failure produced a durable local alert. Analytics, training,
MLflow tracking and the DAG's final verification were upstream-blocked; no new
model or fresh-v7 MLflow experiment/run was created. An independent read-only
post-run audit validated complete bridge/token identity and confirmed source,
serving data and committed Bronze hashes unchanged. This does not claim the
blocked DAG verification task ran. All local acceptance/drill DAGs remain paused.
Existing TPM/RSEM inference inputs retain probabilities 0.36 and 0.5618; no new
reconciliation outputs were applied to serving.

Evidence: [summary](evidence/variant_review_20261023/validation_summary.json),
[audit, mappings and review examples](evidence/variant_review_20261023/reconciliation_audit.json),
[quality](evidence/variant_review_20261023/quality_report.json),
[scheduler](evidence/variant_review_20261023/scheduled_run_database.json),
[NCBI reference receipt](evidence/variant_review_20261023/ncbi_reference_receipt.json),
[isolation verification](evidence/variant_review_20261023/isolation_hash_verification.json),
and [retained v6 alerts](evidence/variant_review_20261023/v6_retry_failure_recovery_alerts.json).

```powershell
# Inspect the retained v7 terminal run without triggering execution.
.venv-win/Scripts/python.exe scripts/run_fresh_acceptance.py --inspect
docker exec genomeflow-acceptance-airflow-local-1 python /opt/airflow/project/scripts/audit_variant_review.py --run-id "scheduled__2026-10-23T00:00:00+00:00"
.venv-win/Scripts/python.exe scripts/check_local_alerts.py --dag-id genomeflow_local_fresh_daily_v7
```


## Remaining gates and next actions

This report retains `dd1e256`/v7 evidence. Current helpers select v8; use the
retained JSON for historical inspection. See the [descriptive/applicability review](annotation_applicability_review.md)
for the subsequent technical review tables and fresh-source checks.

1. Independently review non-gene entity applicability and structural effects,
   including descriptive/missing gene annotations and spans outside the bounded
   overlap scope. Record biological interpretation and explicit evidence; do not
   turn overlap candidates into assertions to meet a percentage threshold.
2. Resolve the remaining exact-reference gaps, chromosome/identifier conflicts,
   missing Ensembl links and ambiguous NCBI symbols. Historical GeneID evidence
   requires a separate reviewed reference; no replacement was inferred here.
3. Complete GTEx retirement/replacement equivalence and unreturned-ID review;
   replacement scores alone cannot authorize expression substitutions.
4. Pass fresh quality, analytics, training, MLflow artifact tracking and final
   verification before enabling daily execution. Review the database migration
   and bridge-aware API/UI consumers before promoting reconciled outputs.
5. Finish multi-day soak, restart/missed-run, retention/capacity, alert acknowledgement,
   escalation/spool recovery, coordinated stack/Kafka recovery and clean-host rebuild.
6. Complete independent scientific/callability/held-out study/time-to-event review,
   second-browser/native-screen-reader/product acceptance and remaining L04–L14/V2
   scope. Public cheapest-cloud deployment follows complete local acceptance.

Raw datasets, complete references and models stay local. The review candidate
retains bounded audit evidence and source. No model promotion, push, merge or
cloud deployment occurred. The primary checkout and staging area are preserved.
