# Source context browser integration review — 2026-10-24

The opt-in review panel passed local browser-to-service integration, responsive
visual checks and the scoped automated/keyboard accessibility checks below.
QA findings were fixed. **The existing gene-link gate remains blocked.** All
SCI-01–SCI-06 decisions remain unsigned; this report grants no scientific or
deployment approval. The legacy result remains 2,895/49,981 (5.79%) against the
unchanged 5% blocking threshold. Fresh schedules v1–v9 remain paused.

## Integration boundary

The actual Windows in-app browser loaded the Vite review server at
`127.0.0.1:5184`; its same-origin proxy called a real FastAPI/Uvicorn service at
`127.0.0.1:8094`. No review responses were mocked. The API read hash-pinned
Parquet under `.tools/population-shapes-20261024/`; legacy variant requests used
the isolated Gold copy from the previous consumer comparison. This is local
browser-to-service evidence, not a production/container deployment or a live
PostgreSQL reader. The preceding SQL rehearsal separately covers that migration.

`scripts/run_browser_review_api.py` supplies the isolated paths and manifest/locus
pins. Run it as a module from the repository root. Start Vite in `frontend/` with
the process-scoped `VITE_CONTEXT_REVIEW_ENABLED=true` and
`npm exec vite -- --config vite.review.config.js`. The dedicated configuration
injects local axe audit controls and a fetch-observation harness only when served
for review. Normal configuration remains unchanged. Both production builds were
checked to exclude the harness; the default build also excludes the review panel.
Both temporary services were stopped after testing, their ports had no remaining
listeners, the temporary browser tab was closed and the viewport override reset.

## Observed service and UI cases

| Case | Actual outcome |
|---|---|
| Haplotype 39353 | CYP2C19 relationship retained under component 1, VariationID 39353 / AlleleID 47951; no parent effect assigned |
| IncludedRecord 15592 | Three source relationships and IncludedRecord/SimpleAllele shown with pending approval and no classification inheritance |
| Source-empty/multi-locus 2374 | Explicit empty-list warning; both chromosome 9 and 20 source loci retained with no preferred locus |
| Identity conflict 6978 | SLC22A18 / GeneID 5002 symbol conflict remains visible and unresolved |
| Pagination 3572 | 137 total; first 50 and next 50 (51–100) loaded from separate real requests |
| Unknown 999999999999 | Real HTTP 404; visible error, no substitute evidence |
| Actual service outage | Stopped only the dedicated API; proxy returned HTTP 502, old evidence disappeared and unavailable alert was shown |
| Recovery | Restarted the same pinned service; submitting the same ID recovered the correct haplotype evidence |

The saved transport receipt contains 14 requests: 12 successful, one 404 and one
502. Every successful response retained the expected manifest pin,
`gate_blocked=true` and `scientific_approval=false`. Timings are observations of
this local run, not a performance acceptance benchmark. Browser case text and
screenshots preserve the visible interpretation and failure states.

## QA fixes and accessibility evidence

The initial review form was cramped and used unstyled controls. Long snapshot
hashes and the relationship table needed explicit narrow-screen layout. The fix
adds wrapping controls with 44 CSS pixel minimum height, wrapping metadata,
single-column mobile descriptions and a separately scrollable relationship
table. The table region is named and keyboard focusable. The result status now
exposes the VariationID and pagination range atomically for assistive technology.
Regression assertions cover the status content, page change and table focusability.

Keyboard observations confirmed input-to-submit Tab order, a visible focus
outline, Enter submission, skip-link focus on `main-content`, and ArrowRight
scrolling of the focused table (scrollLeft 0 to 133.06 CSS pixels). Mobile controls
measured about 44 CSS pixels high. Mobile and tablet document scroll widths
matched their client widths; wide relationships scrolled within the table.

| Browser axe scope | Viewport | Violations | Incomplete rules / nodes |
|---|---|---:|---:|
| Initial full page, haplotype | 1280 × 721 | 0 | 1 / 400 |
| Mobile review, IncludedRecord | 390 × 845 actual | 0 | 1 / 17 |
| Tablet review, haplotype | 769 × 1025 actual | 0 | 1 / 6 |
| Final desktop review, IncludedRecord | 1280 × 900 | 0 | 0 / 0 |

Audits used axe tags WCAG 2 A/AA and 2.1 AA in the real Chromium-based in-app
browser (Chrome 155 user agent). Contrast was enabled. Incomplete checks on
responsive views concern horizontally clipped table cells; the full-page check
also retains incomplete legacy-table contrast nodes. A separate DOM computed
rendered-style calculation examined 40 review text elements, including clipped
columns: minimum 6.69:1, none below 4.5:1, no unresolved gradient/filter/opacity
flags. This is a computed-style bound, not pixel certification; it does not erase
the raw incomplete results.

Only one available browser engine was tested. Native spoken screen-reader
output, an independent second browser, deployment-specific performance/security/
caching and independent release QA remain outside this result. No blanket WCAG
conformance claim is made. The audit controls' gate labels are harness metadata;
the separately captured real API responses supply the gate-state evidence.

## Regression and isolation checks

- 40 API/context/analytics Python tests passed; one existing Starlette/httpx
  deprecation warning. An initial sandbox TestClient stall was stopped and was
  not counted as a pass; the normal local rerun completed.
- All 46 frontend tests passed. The existing jsdom optional canvas warning
  remains; real-browser contrast checks are recorded separately above.
- Oxlint, default build and isolated opt-in build passed. Neither was deployed.
- All 100 pinned live data/gate-control files were unchanged. Source snapshot
  and UI fixture hashes still match the previous consumer evidence.
- All nine fresh schedules were verified paused. No fresh analytics rebuild,
  training, MLflow tracking run, model promotion or gate activation occurred.

## Specific decisions for independent scientific approval

| Decision | Required adjudication |
|---|---|
| SCI-01 | Accept separation of annotation completeness, identity, consumer applicability and biological effect, including source-empty records |
| SCI-02 | Approve submitted/calculated relationship vocabulary and labels, IncludedRecord classification-link treatment and haplotype component versus parent semantics |
| SCI-03 | Decide eligible entities per gene consumer; adjudicate previous-symbol/replacement candidates, conflicts, retired IDs and non-gene records; no automatic replacements |
| SCI-04 | Approve source/reference chronology, inner/outer/display bounds, multiple-locus grain and haplotype location handling per consumer |
| SCI-05 | Approve consumer populations, denominators, missingness and subject-level ML rules; absence of annotation cannot become zero biology |
| SCI-06 | Decide whether and under which restrictions a successor gate may replace the legacy blocker, after scientific and implementation QA approval |

Each decision requires a named independent reviewer, decision, date and rationale
in the packet. All remain null. Successful software compatibility and browser QA
do not grant gene-link quality credit, certify biological effects or authorize
clinical utility/model promotion. The next step is independent adjudication of
this packet; gate activation and the fresh pipeline remain pending that approval.

## Evidence

[Scientific packet](evidence/context_browser_integration_20261024/scientific_evidence_packet.json)
chains the previous consumer packet by SHA-256 and retains the full-population,
migration and consumer evidence. The adjacent execution receipt pins source,
build and browser artifacts. Raw working artifacts remain under
`.tools/browser-context-review-20261024/`; bounded audit JSON, transport/case
receipts, test reports and screenshots are copied beside the packet.

![Desktop source context review](evidence/context_browser_integration_20261024/desktop-review.jpg)
