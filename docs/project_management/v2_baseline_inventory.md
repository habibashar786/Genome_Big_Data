# GenomeFlow V2.0 baseline inventory

Status: active baseline; product changes not started  
Captured: 2026-10-17  
Purpose: establish the Version 1 evidence state before Version 2 changes.

## Classification rules

- **Live**: obtained from a running API or generated artifact and accompanied by
  enough metadata to identify its source.
- **Fixture**: intentionally fixed demonstration content. It must be labelled.
- **Stale-risk**: a fixed value that describes a previously observed state but
  can be mistaken for the current state.
- **Unavailable**: the source cannot supply an evidence-backed result. The UI
  must show the absence and must not manufacture a substitute.

## Route and evidence inventory

| Route | Current data state | Evidence presented | Baseline decision |
|---|---|---|---|
| `/` Overview | Fixture and stale-risk | Fixed totals, ROC-AUC, tests, trends, significance distribution, importance and `21/24` roadmap status | Fails V2 evidence labelling; replace with a live summary contract or visibly label each demonstration value |
| `/variants` | Live or unavailable | Gold-backed variant search plus provenance | Accept; no mock substitution on source failure |
| `/expression` | Live or unavailable | Gold-backed tissue expression plus provenance | Accept; no curated fixture substituted |
| `/predict` | Live or unavailable | FastAPI prediction and local explanations | Accept behavior; correct the misleading `fallback_engine` source/log wording |
| `/evaluation` | Live or unavailable | Persisted model-evaluation artifact | Accept subject to run/model metadata remaining visible |
| `/knowledge` | Live or unavailable | Evidence manifest, data-quality, gene-resolution review and grounded knowledge response | Accept subject to citation-resolution tests |
| `/pipeline` | Mixed | Live service connectivity and test count; fixed phase durations, record counts and last-run narrative | Connectivity is live; fixture sections must retain prominent demonstration labels or become artifact-backed |
| `/about` | Fixture and stale-risk | Fixed test count, AUC and phase status | Replace from release/evidence manifest or label as a frozen Version 1 snapshot |

## Known fixed values

The following are presentation fixtures, not current platform measurements:

- Overview totals: 12,847 variants, 1,203 pathogenic variants, 284 genes and
  8,532 subjects.
- Overview model/test claims: ROC-AUC 0.791 and 94/94 tests.
- Overview monthly trend, clinical-significance distribution and feature
  importance series.
- Pipeline phase durations, record counts, timestamps and status narrative.
- About-page test count, ROC-AUC and phase summary.
- `frontend/src/mockData.js` collections: `MOCK_STATS`, `VARIANT_DATA`,
  `EXPRESSION_DATA`, `SIGNIFICANCE_DIST`, `PIPELINE_PHASES` and
  `FEATURE_IMPORTANCES`.

These values may remain only as clearly identified demo fixtures. They cannot be
used as release evidence or mixed into live scientific results.

## Current live contract surface

| Capability | API path |
|---|---|
| Health/version | `/health`, `/version` |
| Platform connectivity | `/api/v1/platform/status` |
| Variant search | `/api/v1/variants/search` |
| Tissue expression | `/api/v1/expression/tissue` |
| Survival inference/evaluation | `/api/v1/predict/survival`, `/api/v1/predict/evaluation` |
| Analytics | `/api/v1/analytics/views`, `/api/v1/analytics/views/{view_name}` |
| Evidence governance | `/api/v1/evidence/manifest`, `/api/v1/evidence/data-quality`, `/api/v1/evidence/gene-resolution-review` |
| Grounded knowledge | `/api/v1/knowledge/ask` |

## Cause-and-effect controls

| Cause | Required action | Expected effect | Verification |
|---|---|---|---|
| Fixed values resemble live evidence | Add a typed portal-summary API or fixture badges | Users do not mistake demo statistics for findings | Automated scan plus route review finds no unlabeled fixed metric |
| Release/test counts drift across pages | Source them from one release manifest | Overview, About and Pipeline agree | Contract test compares all three views to the manifest |
| Pipeline mixes runtime and narrative state | Separate Live Operations from Example Architecture | A green service does not imply a completed data run | Runtime cards expose timestamps; example cards say Demo |
| Failure source says `fallback_engine` although no fallback runs | Rename it to `live_api_unavailable` and correct the console message | Telemetry and UI describe actual behavior | API-client unit test exercises the failure branch |
| Live evidence may lose context | Require source, release/build, run/model ID and freshness fields | Results remain auditable | UI/API agreement tests reject missing provenance |

## V2.0 evidence still required

- Route screenshots at desktop and mobile widths.
- OpenAPI snapshot and schema compatibility check.
- Frontend build size and primary-route performance baseline.
- Keyboard/accessibility scan for every route.
- Full test, security and runtime-health evidence captured under one baseline ID.
- Git rollback reference and a frozen Version 1 evidence manifest.
- ADRs for information architecture, evidence-state vocabulary and publication
  source policy.

## Gate decision

V2.0 is **complete and approved for local V2.1 development**. Evidence ID
`V2.0-2026-10-17-01` is recorded in `v2_0_gate_evidence.md`. Accessibility,
performance, security, OpenAPI, responsive and runtime evidence is stored and a
rollback mechanism is named. Airflow DAG integrity passed in the Linux
container, all five Java-dependent Spark tests passed, and the evidence-only
review was recorded on 2026-10-18. External release approval remains deferred
to V2.6.
