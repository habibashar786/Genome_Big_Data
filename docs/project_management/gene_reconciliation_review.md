# Audited gene and multi-gene reconciliation review

2026-10-23, Asia/Riyadh. Local review candidate after `7497126`. **Reconciliation is implemented and tested; the fresh-source run still fails the unchanged 5% quality gate at 5.88%. Daily schedules remain paused.**

## Implemented audit and data model

The isolated fresh-source v2 pipeline downloads the official HGNC complete reference alongside the six data collections. HGNC publishes approved symbols, previous symbols and Ensembl identifiers; see its [download documentation](https://www.genenames.org/download/statistics-and-files/) and [archive field documentation](https://hgnc.genenames.org/download/archive/). The reference snapshot used here contains 45,277 records, was retrieved at 10:28:30 UTC on October 23, and carries Last-Modified October 16. Its SHA-256 is `12363916be36f8f6f91879b0faade4eeaac973722de7136ec61329b77f2c2f91`.

`fact_variant` retains one row per source variant and its original gene annotation. `bridge_variant_gene` represents explicit supported variant-to-gene relationships. `variant_gene_audit` retains every source token, mapping method, target, decision, reference version/hash, reviewer, date and policy version. Multi-token annotations receive no preferred scalar gene key, even when aliases converge to one target. Unknown/descriptive annotations, ambiguous current symbols, conflicting historical targets and chromosome conflicts stay visible for review.

A technical `approved` decision means an exact unique current symbol or an exact HGNC approved/previous-symbol cross-reference with one stable Ensembl target in the current reference and matching chromosome. No HGNC `alias_symbol`, fuzzy matching or substring gene extraction is used. The named reviewer is **Codex automated exact-reference technical audit**. Every mapping explicitly records `independent_scientific_review=false`; no human or scientific sign-off is claimed. The 12 exported reference mappings pass the pre-existing cross-reference JSON schema and date validation.

GTEx identifiers absent from the new reference are written to `expression_identifier_review`. Their stable IDs are preserved, and a matching symbol does not trigger substitution. The technical rule set is versioned in `contracts/gene_reconciliation_policy.json`; the governance policy and source SQL schema describe the new tables. SQL is declarative source only: no serving database migration was executed. The gene cross-fact analytics rollup supports the bridge, counts each variant once per linked gene and retains legacy scalar behavior when a bridge is absent. Serving/UI consumers remain pinned to their existing accepted artifacts.

## Verified fresh-source result

The new DAG `genomeflow_local_fresh_daily_v2` produced scheduler run `scheduled__2026-10-23T00:00:00+00:00`, covering October 22–23 UTC. All six data collections and the HGNC reference were fetched live in a new `.tools/airflow-fresh-20261023-v2` namespace. Earlier v1 outputs and failure history were retained.

| Result | Verified value |
| --- | ---: |
| ClinVar Bronze / Silver variants | 50,000 / 49,981 |
| Variant-to-gene bridge links | 48,199 |
| Source-token audit rows | 51,985 |
| Fully resolved variants | 47,044 |
| Variants still lacking complete links | 2,937 (5.876233%, reported 5.88%) |
| Explicit multi-token variants | 625 |
| Fully resolved multi-gene variants | 165 |
| Exact HGNC token mappings / unique technical cross-references | 27 / 12 |
| GTEx stable IDs pending review | 1,584 of 56,200 genes (2.82% warning) |
| Successful / failed / upstream-blocked tasks | 12 / 1 / 4 |

The prior v1 scalar-null diagnostic was 3,093/49,981 (6.19%). The new complete-link metric is 2,937/49,981 (5.88%). These are explicitly different representations: scalar nulls now total **3,102**, including fully resolved multi-gene variants which intentionally have no preferred scalar gene. The denominator remains **all source variants**. A variant is covered only when every token is approved; partial links and non-gene descriptions remain unresolved. The 1% warning and 5% failure thresholds are unchanged. Bridge/audit identity, complete source-token coverage, foreign keys and duplicate relationships are checked before calculating coverage.

An in-memory comparison against the retained v1 snapshot produced the same 2,937 unresolved result without rewriting v1 Gold. Fresh v2 outputs and the independent audit export confirm it. Token-level audit categories are 48,174 exact unique current matches, 27 HGNC reference matches, 2,432 non-gene annotations, 1,300 unresolved symbols, 51 ambiguous current-symbol tokens and one chromosome conflict. These are token counts, not disjoint variant counts.

The quality task failed as designed and emitted a local failure alert. Analytics, training, tracking and final pipeline verification were upstream-blocked. No v2 MLflow experiment/run or new trained model was created. All daily and drill DAGs are paused; v2's configured next boundary is October 24 00:00 UTC / 03:00 Riyadh, but it will not execute while paused. Original source bytes, committed fresh inputs and serving data were hash-verified unchanged during the run. TPM and RSEM inference regression inputs retain probabilities 0.36 and 0.5618.

## Acceptance checks

| Check | Result |
| --- | --- |
| Full Python/Spark suite | 152 passed; one existing SQLAlchemy deprecation warning |
| Focused reconciliation/quality/analytics checks | 41 passed (overlaps full suite) |
| DAG checks | 14 passed; existing Airflow deprecation warnings |
| Frontend checks | 36 passed; existing optional-canvas warning |
| Serving / RSEM checks | 9 / 14 passed |
| Technical cross-reference schema/date validation | 12 records passed |
| Focused Ruff / Airflow pip check | Passed |
| Fresh complete pipeline | Failed at quality; recorded as an acceptance gap |

Coverage includes ambiguity and chromosome rejection, explicit historical-symbol provenance, multi-gene cardinality, no GTEx symbol fallback, bridge corruption/foreign-key detection, annotation preservation, counting multi-gene variants once per linked gene, and retaining all variants in the quality denominator. The real v2 quality failure also verifies local callback delivery. The earlier bounded retry/recovery/terminal-alert drill remains retained in the fresh-ingestion review; it was not rerun over its single-use identity.

## Operating and remaining work

Historical v2 commands below used the source revision at `3bfd8ea`. Current helpers
select the newest isolated DAG; use the retained v2 JSON for historical inspection.
See [structural/GTEx follow-up](structural_gtex_review.md) for the subsequent run.

```powershell
# Read the retained terminal v2 result; this does not trigger execution.
.venv-win/Scripts/python.exe scripts/run_fresh_acceptance.py --inspect
docker compose -f compose.airflow-local.yml exec -T airflow-local python /opt/airflow/project/scripts/audit_gene_reconciliation.py --run-id "scheduled__2026-10-23T00:00:00+00:00"
.venv-win/Scripts/python.exe scripts/check_local_alerts.py --dag-id genomeflow_local_fresh_daily_v2
```

1. **Blocking:** resolve the remaining explicit symbols using additional versioned authoritative identifiers where available; retain ClinVar stable GeneID fields for cross-reference evidence. Define reviewed handling of structural/non-gene descriptions and ambiguous relationships. A description such as “covers N genes” supplies insufficient explicit identities for automatic links. Preserve the gate and failed snapshots while extending evidence.
2. Reconcile the 1,584 GTEx IDs using release/retirement evidence; complete independent review of technical mappings and cross-release/callability assumptions. No stable-ID-to-symbol fallback is authorized by this implementation.
3. Rerun quality, bridge-aware analytics, training and fresh-source MLflow verification after reconciliation passes; resume daily execution only after full success. Verify serving/UI bridge integration and a database migration before any artifact promotion.
4. Multi-day soak, restart/missed-run behavior, retention/capacity, alert acknowledgement/escalation/spool recovery, coordinated Airflow/MLflow/database/artifact and Kafka recovery, and new-host rebuild remain open.
5. Locked held-out study and scientific/time-to-event review, second-browser/native screen-reader and independent product acceptance, pre-existing import-order cleanup and remaining L04–L14/V2 scope remain. Cheapest-cloud/public deployment follows complete local acceptance.

Evidence: [summary](evidence/gene_reconciliation_20261023/validation_summary.json), [audited mappings and counts](evidence/gene_reconciliation_20261023/reconciliation_audit.json), [multi-gene samples and artifact hashes](evidence/gene_reconciliation_20261023/variant_gene_samples.json), [technical cross-references](evidence/gene_reconciliation_20261023/technical_cross_references.json), [quality result](evidence/gene_reconciliation_20261023/quality_report.json) and [scheduler result](evidence/gene_reconciliation_20261023/scheduled_run_database.json). Raw datasets and the full HGNC file remain in local storage; Git retains source and safe evidence. No push, merge, model promotion or cloud deployment occurred.
