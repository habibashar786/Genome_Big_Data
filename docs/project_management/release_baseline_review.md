# Local release baseline — review candidate

Prepared: 2026-10-21. This is a local review snapshot, not an accepted release,
public deployment, merged branch or approval of research/model outputs.

**Latest update (2026-10-23, Asia/Riyadh):** descriptive annotation and non-gene
applicability review now covers all 49,981 variants, retaining source-reported
counts, named subset mentions and exact biological-region annotation evidence.
Fresh v8 acquired nine sources, completed Silver/Gold/Spark and passed the new
review-integrity check. Gene-link quality still fails: 2,895/49,981 variants
lack complete links (5.79%, above the unchanged 5% threshold). No review credit,
gene projections or denominator exemptions were introduced. All local schedules
are paused; analytics/training/tracking remain blocked. See the [applicability review](annotation_applicability_review.md)
for 212 Python/Spark tests, 14 DAG checks, 36 frontend tests, 9 serving and 14 RSEM
checks, rolled-back bootstrap SQL validation, verified isolation hashes and the
unsigned independent-review worksheet. Parent `dd1e256` evidence remains in the
[identifier review](variant_identifier_review.md). Full-project/scientific acceptance remains open.

## Candidate purpose

Capture the complete currently implemented platform source, local Compose
integration, V2 evidence-safe UI, tests and acceptance artifacts in a reviewable
Git commit. This includes previously uncommitted core/backend/infrastructure
work; it does not represent all remaining V2/E-track scope as implemented.

The review candidate is prepared through a separate Git index and a new
`codex/release-review-*` branch. The existing checkout, HEAD, staging area and
uncommitted work remain in place. Candidate identity and changed-file list are
recorded separately after commit creation to avoid a self-referential hash.

## Included and excluded

Included: application/pipeline/ML sources, tests, contracts/governance, frontend
source and package lock, Docker/CI/IaC source, requirements locks, documentation,
safe templates and retained evidence. Existing HEAD files remain in the tree.

Excluded: real .env files, credentials, datasets/models, database/MLflow volumes,
Terraform state/real tfvars, dependencies, checkpoints/rootfs exports, build output
and caches. .env.example and dev.tfvars.example contain explicit placeholders.
High-confidence credential-pattern screening is a check, not a security audit.

## Contrast review update

The prior Discover exclusions resolve to two illustration labels after the
initial page transition settles. Labels now use opaque backgrounds; the SVG
owns the decorative drop-shadow, so the labels are not filtered. Deployed
Discover measurement: 64 English text elements checked, zero skipped, zero
failures; minimum computed ratio 5.85:1.

The headline uses background-clip:text. Its gradient stops must be evaluated as
foreground paint, not as a background behind transparent text. The initial
scanner false positive and corrected read-only scanner are retained under
`evidence/v2_1_final_review/`. This remains a computed-colour bound check, not
pixel-level certification or every hover/error/result state.

## Second-browser result

Not performed: the connected browser inventory exposes only the in-app browser
and MCP Apps. No independent Chrome/Edge/Firefox session is available. A second
tab or viewport is not a second browser. No browser was installed and no result
was fabricated. This remains a gate blocker alongside native screen-reader and
independent review.

## Validation and review order

- Focused frontend contrast change: 34 tests pass, Oxlint clean, container build
  and local frontend replacement succeeded. Backend application source unchanged.
- Prior baseline: 23 API/inventory tests, nine proxy smoke checks, 27 responsive
  checks and isolated feature-flag/application-recovery checks.
- Review in order: contracts/security/configuration → source/data/model lineage →
  API/serving and compatibility → UI evidence/missing-data/request states → tests
  and docs. Older component test totals in historical documents are dated results.
- Confirm that intended source is captured, safe templates contain no credentials,
  acceptance claims match artifacts, and incomplete research scope stays labelled.

## Remaining before acceptance

Second browser, native screen-reader/spoken-output journey, representative
hover/focus/error/generated-result coverage and named independent acceptance.
The source snapshot is for review. The drill below proves bounded file/database
recovery; the failed and untested pipeline/volume/soak gates remain open.

Do not merge, push, publish, delete branches or reset the active workspace as
part of reviewing this candidate. The receipt supplies comparison commands.

## Initial pipeline and recovery review — 2026-10-21 (superseded in part)

**Decision: full local acceptance fails/remains open.** Existing Bronze replay
and bounded restore checks succeeded, but Spark and real-data ML do not complete.
This is useful diagnostic evidence, not an accepted end-to-end release.

| Check | Result / boundary |
|---|---|
| File backup/restore | 97 files, 117,426,210 bytes; full restored SHA-256 map equals source; deliberate corruption detected and repaired; live data hashes unchanged |
| PostgreSQL recovery | Logical dumps restored into new `genomeflow_recovery_20261021` (65 tables) and `airflow_recovery_20261021` (73 tables); live databases retained |
| Bronze → Silver | All five promoters passed on existing September 24 local Bronze; no upstream re-download or source freshness claim |
| Gold | Nine tables rebuilt, including 299,936 variants, 3,034,800 expression observations, 2,200 mutations and 2,235 subjects |
| Quality | No hard failure; WARN for 4.67% unresolved variant gene keys and 2.82% unresolved expression gene keys |
| Analytics | All eight views materialized in 17.636 seconds after eliminating cross-fact fan-out |
| Spark | Actual attempt fails with Hadoop `NativeIO$Windows.access0`; final diagnostic run explicitly marks it blocked |
| ML from actual Gold | Fails with `ValueError: Columns must be same length as key`: tissue-level Gold expression has no subject key, leaving all expression features missing; no replacement model produced |
| Kafka | Actual Compose broker: two isolated events; one valid Bronze row and one invalid event round-tripped through DLQ; production handlers with CLI transport, not long-running consumer supervision |
| Python | 99 non-Spark/non-DAG tests pass; focused final regression suite 19 pass (overlapping totals, not additive) |
| Airflow | All 10 repository DAG assertion functions pass inside running Compose Airflow; no DAG import errors; no full task execution claim |
| Serving | Rebuilt API deployed, nine proxy/API/inference checks pass, seven platform services report healthy; served model retained |

Source corrections: Gold loader accepts the builder's `.parquet` filenames;
missing Gold cannot silently trigger synthetic training (explicit opt-in only);
the DQ task now blocks analytics/ML; analytics aggregates facts before joining so
expression averages are not weighted by variant/mutation multiplicity. Tests
cover the loader, synthetic opt-in, DQ dependency and average correctness.

Runtime API image: `sha256:18f911326ad6524e8f6fbd28273086ba86a52098a04f114b31ea03130db54fd7`.
Frontend image: `sha256:8a4447bfd4f5a5de8edb4c97d756491d55af73451f1dd9ba022527c0b35072dc`.
The API embeds the documentation present at build time; this later review report
is a workspace/Git artifact. No claim that embedded docs have the final receipt.

Evidence and exact commands: [pipeline/recovery report](pipeline_recovery_review.md),
and `evidence/pipeline_recovery_20261021/` (receipts, test XML, retained attempt logs).
Raw backups, datasets and model artifacts remain under ignored `.tools/`.

### Remaining acceptance gaps, in execution order

1. Package a writable, dependency-complete Linux pipeline/Airflow runtime. Current
   Airflow mounts the project read-only and lacks PySpark, Java, SHAP and Kafka
   client dependencies. Execute an actual DAG run and the full Spark tests there;
   verify GTEx full-per-sample mode separately if claiming that scale.
2. Resolve the ML input contract: subject outcomes (56 currently missing), `age`
   versus `age_at_diagnosis`, mutation gene-key joins, and absence of subject-level
   expression. Do not substitute GTEx tissue measurements for cohort expression,
   zero-fill unavailable biology, or promote the prior synthetic/exploratory run.
3. Reconcile source releases and unresolved gene identities, then rerun the
   entire batch/ML evaluation and lineage checks on the same accepted candidate.
4. Prove Kafka consumer offsets/crash/replay and broker-volume restore; pair
   MLflow artifact-volume restore with restored metadata; test Airflow restart
   against its restored metadata in isolation. Logical DB restore did not test
   roles/PITR, new-host rebuild or coordinated platform recovery.
5. Complete fresh-start/rollback, scheduled-job/alert drills, measured soak and
   capacity checks. Restore databases are intentionally retained locally; dumps
   contain operational metadata and must remain outside Git.
6. Second browser, native screen reader, broader UI states and named independent
   product/scientific/QA decisions remain open, as do L04–L14 research/product scope.

The earlier sandboxed processes stalled and were interrupted; the full Windows
suite was also interrupted at Spark. Only completed suites above are passes.
There was no cloud deployment, push, merge or release approval.
