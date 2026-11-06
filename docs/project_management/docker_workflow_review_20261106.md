# Researcher and student workflow review — completed 2026-11-06

The local Docker project is available at http://127.0.0.1:3000/results. Representative workflows across every implemented route family and the planned-workspace states were exercised. This is bounded software verification, not scientific, operational activation or full accessibility acceptance. Evidence directories retain their November 5 run labels.

## Issues fixed and deployed

1. **Search could reopen the wrong gene.** Discover initially handed off AGL correctly, but changing to BRCA1 left `gene=AGL` in the URL. Reload silently restored AGL. Gene and significance filters now derive from and update URL parameters. A browser reload and regression verify the displayed BRCA1/Pathogenic query survives.
2. **Significance filters hid returned evidence.** The Docker API returned 15 AGL records for its source-text Pathogenic query, while the client displayed only eight after applying a second exact-match filter. The client now retains API results, including combined and conflicting classifications, and explains text-search semantics. Original labels remain unchanged; a filter match does not reclassify a variant. The VUS shortcut queries source Uncertain significance. Regression tests cover both cases. Browser verification confirms 15 displayed records.
3. **Docker data-quality endpoint crashed.** The runtime image omitted `data_transformation`, used by read-only quality checks. The image now includes that package. `/api/v1/evidence/data-quality` returns its actual failed/warning checks instead of HTTP 500. The unchanged gene-link gate remains failed; no threshold or population change was made.

API and frontend images were rebuilt and replaced using the existing pinned, read-only review override. Schedulers were not started. No source/data migration, model promotion, training or scheduled execution was performed.

## Workflow coverage

| Area | Observed result |
| --- | --- |
| Discover | Keyboard gene search reaches the variant query |
| Variant Explorer | Gene/significance query reload, combined/conflicting labels, desktop keyboard sorting, narrow cards, empty and input-validation states checked |
| Data Atlas | Source files and lineage visible; missing sample-linked RSEM collection explicitly degraded |
| Expression | TP53/BRCA1 tissue comparison and accessible value-table disclosure checked; 15 displayed tissue rows, gaps preserved |
| Context review | All three pages of 137 relationships for 3572 traversed by keyboard; final-page complete JSON includes all 137 rows and exactly matches Docker API |
| Evidence graph | Missing-record alert followed by successful valid-ID resubmission; population filter and Space-key provenance inspection checked |
| Knowledge | Local questions retrieve citations; quality checks visibly report fail/warn; HTTP refusal behavior checked without model generation |
| Prediction | Missing model contract visible; Run Live ML Prediction disabled |
| Evaluation | Missing evaluation artifact visible; API explicitly returns 404, no mock metrics |
| Pipeline | Live connectivity and labelled demonstration task snapshot remain distinct |
| Targets, Findings, Literature, Models, Operations | Tool links and planned integration labels visible; unimplemented capabilities are not accepted as working workflows |
| About and Results | Scope, review instructions, scientific boundaries and recorded assessment visible |
| Viewports | Desktop table at 1280px and mobile cards at 390px retain filtered records; document width does not exceed viewport; temporary override reset |

The HTTP matrix covers valid/empty/error searches, expression, graph and context exports, manifests, data quality, gene review, missing model artifacts and repository knowledge. These checks do not exhaust all variants, browsers, assistive technologies, service outages or long-running workloads.

## Verification

- Frontend: **69 tests passed** across 16 files, including three new regressions.
- API/data quality: **27 tests passed**; existing Starlette/httpx deprecation warning remains.
- Docker HTTP workflow matrix: **37 checks passed**.
- Docker builds and API/frontend health: passed. Lint exits zero with existing ContextReview ref warnings; no warning-free claim is made.
- Browser observations and download parity are retained under `evidence/docker_workflows_20261105/`.
- All **24** retained source, serving and policy pins remain unchanged.

## Final state and remaining gates

All seven monitored services are healthy. All **15 DAGs remain paused**, and scheduler and DAG processor containers remain exited. Scientific approval, runtime activation and model promotion remain false/pending. The biological supplement remains pinned to `698979885e03734a2cb32cf0eab95df0daadc50099600412e2c80c6414e95bd2`: 501 variants and 2,344 population observations. No unresolved source evidence was filled with a substitute or zero.

Missing RSEM data, unavailable model/evaluation artifacts, post-gate analytics, unresolved gene quality/source discrepancies, independent scientific review, native screen-reader acceptance and planned integrations remain open. These are separate from healthy service connectivity and the repaired software workflows. Existing context-pagination ref warnings remain an engineering limitation, although pagination and complete export passed this review.

Changes remain local after GitHub checkpoint `d7a165a`. The deployment override and startup boundaries remain documented in `full_local_deployment_review_20261105.md`.
