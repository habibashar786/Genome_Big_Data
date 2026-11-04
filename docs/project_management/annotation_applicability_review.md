# Descriptive annotation and non-gene applicability review — local acceptance

This review follows candidate `dd1e256`. It adds explicit technical evidence for
aggregate gene descriptions, named subsets and non-gene entity annotations.
Gene-link acceptance and independent scientific applicability/effect review remain
separate requirements.

## Review rules and outputs

The strict parser preserves source-reported counts in “covers N genes …” and
“subset of N genes: …” annotations. It records named subset symbols separately;
missing, unrecognized, duplicate-name and inconsistent-count cases stay explicit.
A reported count does not enumerate a gene set. “None … curated to show dosage
sensitivity” does not mean that the variant affects no genes or has no biological
relevance. Even a named subset the same size as the stated count is not
promoted into a complete gene set by this review.

`variant_description_review` retains each descriptive source token and parsed
claim. `variant_source_gene_mention` retains named symbols, with optional exact,
unique, same-chromosome current-gene candidates. These relationships are source
mentions only; they do not enter the approved gene bridge or complete its
unresolved descriptive token. No overlap, historical alias or fuzzy inference
supplies missing names.

`variant_entity_annotation` verifies an exact current NCBI biological-region
annotation only when source identifiers and chromosomes agree. [NCBI RefSeq
Functional Elements](https://www.ncbi.nlm.nih.gov/refseq/functionalelements/)
distinguishes these non-genic records from conventional genes. Verified annotation
identity does not establish regulatory targets, functional effects or clinical
significance. [NCBI Gene help](https://www.ncbi.nlm.nih.gov/books/NBK3841/?report=reader)
also describes broader “other” types; other/unknown records remain unestablished
for gene-model projection rather than being automatically declared non-gene.

`variant_applicability_review` covers every source variant and records description,
mention and entity counts, current gene-link status and a technical scope class.
“Biological-region annotation only” describes the supplied annotations, not every
possible gene affected by the variant. Mixed and unestablished cases retain their
uncertainty. Every review record has zero quality credit and
`independent_scientific_review=false`; no entity is automatically projected to an
Ensembl gene. Policy version is `annotation-applicability-v1`.

The new quality check verifies full variant/token coverage, unique relationships,
source parsing, named-candidate foreign keys/symbol/chromosome, entity-audit
provenance, summary counts and the prohibition on quality credit, gene projection
or independent-approval claims. Missing or corrupted required outputs fail the
check. Passing integrity verifies the review representation; it does not approve
biological applicability. The all-variant denominator and 1%/5% gene-link thresholds
are unchanged.

## Verified fresh-source results

| Check / measurement | Verified result |
| --- | --- |
| Python/Spark tests | 212 passed; one existing SQLAlchemy warning |
| DAG checks | 14 passed; existing Airflow deprecation warnings |
| Frontend / serving / RSEM | 36 / 9 / 14 passed |
| Focused Ruff / Airflow pip check | Passed |
| Bootstrap SQL | Passed in isolated transaction; rolled back; no migration |
| Fresh acquisition | Nine sources successful |
| Successful / failed / upstream-blocked tasks | 14 / 1 / 4 of 19 |
| New applicability integrity check | Passed |
| Variants with applicability reviews | 49,981 |
| Descriptive tokens reviewed | 2,432 |
| Named subset mentions | 4,547; 4,520 exact same-chromosome candidates |
| Entity annotations | 1,191 |
| Biological-region annotations verified | 1,189 |
| Gene bridge links / complete variants | 48,300 / 47,086 |
| Gene-link incomplete variants | 2,895/49,981 (5.792201%) |
| Independent review worksheet | 2,895 pending variants; blank decisions, not ingested |

Description classes retain source uncertainty:

| Source description class | Tokens |
| --- | --- |
| reported gene set with named subset | 1,339 |
| reported gene count no named genes | 981 |
| missing gene annotation | 111 |
| unrecognized annotation | 1 |

Full-variant scope classes describe annotations, not biological-effect acceptance:

| Technical annotation scope | Variants |
| --- | --- |
| explicit gene annotations complete | 47,086 |
| descriptive or missing gene set unestablished | 2,432 |
| mixed gene or unresolved and region annotations | 427 |
| biological region annotation only | 21 |
| gene relationship unestablished | 15 |

**The gene-link quality gate still fails at 5.79% against the unchanged 5%
threshold.** These technical classifications add no gene links or denominator
exemptions. Parent `dd1e256` also retained 2,895/49,981 incomplete variants. The
review identifies the remaining evidence and model-applicability work; it does
not declare the non-gene or descriptive cases scientifically accepted.

Analytics, training, MLflow tracking and final DAG verification were upstream-blocked.
No fresh-v8 model or MLflow experiment/run was created. A separate read-only
post-run audit verified review integrity and confirmed source code, serving data
and committed Bronze hashes unchanged. This does not claim the blocked DAG
verification task ran. The quality failure produced a durable local alert and all
local acceptance/drill schedules remain paused. Existing TPM/RSEM regression
inputs retain probabilities 0.36 and 0.5618; no review tables were applied to serving.

The local unsigned worksheet is [available here](C:/Users/ashar/Documents/rpa_claude_desktop/Genome_Big_Data/.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/independent_applicability_review.csv).
It includes variant IDs, original annotations, source intervals, technical review
counts and blank reviewer/date/decision/evidence/rationale fields. The exporter
refuses to overwrite it. It is a review input; this pipeline does not ingest its
decisions. The [worksheet receipt](evidence/applicability_20261023/review_queue_receipt.json)
pins its hash and source revision; the CSV remains outside the Git snapshot.

Evidence: [summary](evidence/applicability_20261023/validation_summary.json),
[bounded audit and examples](evidence/applicability_20261023/reconciliation_audit.json),
[quality report](evidence/applicability_20261023/quality_report.json),
[scheduler receipt](evidence/applicability_20261023/scheduled_run_database.json),
[isolation hashes](evidence/applicability_20261023/isolation_hash_verification.json),
and [bootstrap SQL check](evidence/applicability_20261023/bootstrap_schema_check.txt).

```powershell
# Inspect the retained terminal v8 run; does not resume or trigger execution.
.venv-win/Scripts/python.exe scripts/run_fresh_acceptance.py --inspect
docker exec genomeflow-acceptance-airflow-local-1 python /opt/airflow/project/scripts/audit_applicability_review.py --run-id "scheduled__2026-10-23T00:00:00+00:00"
.venv-win/Scripts/python.exe scripts/check_local_alerts.py --dag-id genomeflow_local_fresh_daily_v8
```


## Remaining work and review order

1. Review the full descriptive gene-set evidence, missing annotations and the
   unrecognized source grouping. Obtain authoritative explicit relationships;
   a count, curated subset or interval overlap cannot supply an enumerated set.
2. Review biological-region applicability and functional evidence, mixed gene/region
   annotations and broader other/unknown entity types. Establish the intended
   entity model and acceptance criteria with independent evidence. This update
   introduces no denominator exemptions or automatic effect decisions.
3. Resolve remaining gene-reference/chromosome conflicts and GTEx retirement,
   replacement-equivalence and unreturned-ID gaps. No expression substitutions
   or structural gene projections were applied.
4. Pass fresh quality, analytics, training, MLflow tracking and final verification
   before enabling daily execution. Review bridge/entity consumers in the API/UI
   and a database migration before promoting any new outputs. The SQL changes
   are bootstrap definitions; no existing database migration was executed.
5. Complete multi-day soak, restart/missed-run, retention/capacity, alert acknowledgement,
   escalation/spool, coordinated stack/Kafka recovery and clean-host rebuild checks.
6. Complete independent scientific/callability/held-out study/time-to-event review,
   second-browser/native-screen-reader and product acceptance, and remaining
   L04–L14/V2 scope before public cheapest-cloud deployment.

Raw references, new Parquet tables, review worksheet and models remain local.
The Git candidate retains source, schema/contracts and bounded evidence. No model
promotion, push, merge or cloud deployment occurred. The primary checkout and
staging area are preserved.
