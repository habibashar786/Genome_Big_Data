# V2.1 evidence-safe UX foundation — slice 1

Status: complete  
Date: 2026-10-18  
Rollback baseline: `950f5ed`

## Delivered

- Reusable `ProvenanceDrawer` with source, artifact, release, run/lineage,
  freshness and research disclaimer fields.
- `FreshnessBadge` states for current, stale and unknown evidence.
- Reusable `LimitationPanel` and `ConflictPanel` components.
- Live Variant Explorer and Expression routes now use the same inspectable
  provenance presentation.
- Discover now exposes its research boundary as a persistent limitation panel.
- Mobile provenance layouts collapse to a readable single column.

No API contract, scientific value, dataset, model or promotion state changed.

## Verification

| Check | Result |
|---|---|
| Oxlint | Pass |
| Vitest | 6/6 pass |
| Production build | Pass |
| New component semantics | Text labels accompany all colors/icons |
| Rollback | Restore commit `950f5ed` or disable V2 with `VITE_V2_UI_ENABLED=false` |

## Slice 2: information architecture

Status: complete

- Added stable routes for Data Atlas, Targets, Findings, Literature, Models and
  Operations.
- Reorganized V2 navigation around the scientific workflow while preserving all
  V1 routes as compatibility destinations.
- Each new workspace states its scope and maturity, then links only to existing
  live tools. Planned literature and synthesis integrations are not represented
  as live data.
- Added compact, horizontally scrollable bottom navigation for small screens.

Verification: Oxlint passed, Vitest passed (6/6), production build passed, and
`git diff --check` passed.

## Slice 3: live Data Atlas inventory

Status: implemented in source; runtime/browser review pending.

- Added read-only `GET /api/v1/evidence/datasets`, consuming the source registry
  and local silver lineage without loading genomic tables or changing data.
- Data Atlas displays registered versions, build, access/terms-review notes,
  silver collection availability, recorded promotion timestamps and row flow.
- Loading, empty, degraded and unavailable states are explicit; retry is
  available after failure. Unknown row counts remain unknown; zero stays zero.
- Freshness remains unknown: a recorded promotion timestamp does not establish
  publisher freshness. Gold availability is not inferred from silver files.
- The existing V2 flag restores the route hub at `/data` when disabled.

Verification: frontend 10/10 tests, clean Oxlint and production build; inventory
backend test passes for missing/corrupt lineage and zero/unknown counts. Local
inventory read found four registered sources and five available silver
collections with recorded lineage. Broader API validation did not finish;
this is not a claim of deployment, browser QA or V2.1 gate closure.

Objective: replace the Data Atlas placeholder with traceable local inventory.
API change: additive dataset endpoint; existing contracts unchanged.
Risk: registry entries and lineage can be incomplete or stale; show the recorded
values and limitations rather than certifying freshness or source licensing.
Rollback: disable `VITE_V2_UI_ENABLED` and rebuild the frontend; the read-only
endpoint can remain unused. No dataset/model migration is involved.

## Next V2.1 slice

Review Data Atlas in the browser, verify accessibility and API/UI agreement,
and close remaining evidence-labelling gaps before V2.1 gate review.

## Slice 4: evidence-label and missing-data audit — 2026-10-19

Implemented fixes:

- Provenance no longer treats a lineage timestamp as verified freshness. Release,
  reference build, run ID and recorded lineage date are separate fields.
- Removed invented variant chromosome/position/alleles, phenotype and allele
  frequency defaults. Missing values display `Not recorded`; observed zero stays
  zero. Counts are labelled as summaries of at most 100 returned rows.
- Expression comparisons join by tissue name rather than row position and retain
  missing TPM as null, rather than zero. Added a readable tissue-value table and
  an explicit 15-tissue display limit.
- Legacy Overview metrics/charts and Pipeline example metrics/DAG are visibly
  labelled fixtures. About removes stale AUC/test claims and labels its roadmap
  as a dated documentation snapshot; cloud design is not deployment.
- Live platform connectivity no longer reports hard-coded passing tests or zero
  vulnerabilities. Verification fields are null with explicit unavailable status.
- Corrected case-sensitive uncertain/benign summary matching in Variant Explorer.

Validation: 14 frontend tests pass, Oxlint and production build pass; 23 combined
API/inventory tests pass outside the sandbox (one existing TestClient deprecation
warning). Regression tests cover missing vs zero, reordered/missing tissues,
timestamp-only freshness and unmeasured verification fields. Browser confirmed
live missing variant fields and the separate provenance fields. Screenshot:
`evidence/v2-label-audit/variant-provenance.png`.

At this checkpoint, loading/error transitions still required review; slice 5
below addresses that gap. Full cross-route accessibility/contrast and mobile
visual review remain open. This is not V2.1 approval or a Docker release.

## Slice 5: query-bound loading and error states — 2026-10-19

Objective: distinguish pending, failed and empty evidence, and prevent a prior
query's results/provenance from being displayed under changed filters.

- Shared request lifecycle associates results with query/retry identity and
  ignores responses after cleanup. Changing a query immediately hides old data.
- Variant Explorer displays loading status while pending; summary counts appear
  only after successful completion. Failures show an alert and retry button;
  successful empty responses explicitly report no matches.
- Expression hides charts, table and provenance until the selected request
  completes successfully. Empty and unavailable states are separate; failed
  comparisons cannot display a partial prior chart. Retry is available.
- Added accessible gene-control labels and prevented selecting the same gene
  on both sides of an expression comparison after changing the primary gene.
- API, data artifacts, models and scientific calculations remain unchanged.

Validation: 17/17 frontend tests pass, Oxlint clean and production build passes.
New lifecycle tests cover pending → failed → retry → empty, changed-query stale
data removal, out-of-order responses, expression requery and failed comparison.
Browser verified live query loading followed by a successful empty response;
captured `evidence/v2-request-states/variants-empty.png`.

Rollback: revert this slice's page/request-hook changes; no data migration or
backend release is required. Existing API contracts are unchanged.

Next: full cross-route keyboard/contrast accessibility review and mobile visual
sign-off, followed by a V2.1 gate evidence review. Gate remains open.

## Slice 6: accessibility and mobile review — 2026-10-19

Implementation and verification are recorded in `v2_1_accessibility_review.md`.
Delivered skip navigation, route focus/scroll reset, keyboard sorting, form
labels and improved shared text contrast. Frontend 31/31 tests pass; lint/build
pass. Mobile Atlas, Discover and Expression evidence is captured, including
expression unavailable-to-retry recovery. Structural scans now include all V2
navigation hubs and supporting legacy route forms/unavailable states.

V2.1 remains open for the explicitly listed rendered-contrast, screen-reader,
additional viewport/generated-result and independent gate checks. No Docker
deployment or final accessibility certification is claimed.

## Slice 7: rendered contrast and generated ML results — 2026-10-20

See `v2_1_results_review.md` for scoped results, artifacts and remaining gates.
The generated-result gap is addressed with submitted-input snapshots, explicit
model probability semantics, accessible status/view controls and validation.
Rendered solid/composited contrast checks passed for Atlas and prediction/result
states; a transient button contrast/focus defect was fixed. Mobile/tablet result
layouts were inspected. Frontend 33/33 tests pass; lint/build pass.

Remaining gate work is manual screen-reader validation, broader rendered
contrast/cross-browser coverage, independent review and repository/rollback
consolidation. These cannot be inferred from the automated checks. V2.1 remains
open; existing Docker application is unchanged.

## Slice 8: acceptance packet and source checkpoint — 2026-10-21

Added the missing reusable ReviewStatus component, driven by the evidence
manifest's promotion-review gate, with explicit unknown/unavailable states and
no inferred model promotion. Added a source-only, hash-verified checkpoint
generator that includes uncommitted source and excludes runtime data/secrets.

`v2_1_gate_evidence.md` maps the original acceptance criteria to evidence and
names the remaining manual checks, independent decision and rollback drill.
Gate remains open. Source checkpoint receipt is stored separately after capture.

Validation: frontend 34/34 tests, Oxlint/build pass; checkpoint generator Ruff
passes. Archive hash and all 220 restored files were verified in a separate
`.tools/restore-drills/` directory. Receipt:
`evidence/v2_1_checkpoint_receipt.json`. This proves source recovery only, not
dependency, data/model, database or container restoration.

## Slice 9: deployed baseline and acceptance review — 2026-10-21

`v2_1_compose_acceptance_review.md` records the verified image/source/dependency
baseline, 27 responsive checks, 1,544 scoped contrast measurements and isolated
feature-flag/application-recovery tests. The live V2 portal was not rolled back;
temporary acceptance containers were removed and the original motion setting
restored. No app source changed during this review.

Native screen-reader execution, ten excluded filtered elements/second-browser
coverage, independent approval and a reviewed Git release reference remain open.
`v2_1_manual_acceptance.md` provides the unfilled reviewer record. No approval or
spoken-output verification is fabricated.

## Slice 3 runtime review — 2026-10-19

- Existing preview on port 5173 correctly displayed an unavailable state when
  its older backend returned HTTP 404 for the inventory route.
- Current API source was verified separately on localhost:8002; isolated Vite
  preview on localhost:5181 uses `GENOMEFLOW_DEV_API_TARGET` to select that API.
  Default development routing remains localhost:8000.
- Browser QA found Atlas styles in an unimported App.css file. Moved them to
  index.css; desktop now displays the intended responsive card grid.
- Four source cards and five collection row flows matched the live API:
  GTEx 56200 → 56200; ClinVar 300000 → 299936; cBioPortal clinical
  71571 → 71571; cBioPortal mutation 2209 → 2200; Ensembl 78733 → 78733.
- Mobile DOM measurement at width 390 reported document scrollWidth 384;
  no horizontal document overflow. Viewport override was reset afterward.
- Desktop screenshot: `evidence/v2-atlas/desktop.png`. Mobile screenshot capture
  failed in the browser tool; mobile visual sign-off remains pending.
- Frontend: 12/12 tests, clean Oxlint, production build passes. Added a keyboard
  retry/recovery test and populated-page axe WCAG checks. Color contrast was
  excluded from the jsdom scan; this is not a full accessibility certification.
- Focused inventory backend tests: 2/2 pass, including HTTP contract validation.
  Restricted-sandbox HTTP tests stalled; the same tests pass outside it.
- Combined inventory and existing API regression suite: 23/23 pass outside the
  sandbox; focused Ruff checks pass. One existing TestClient/httpx deprecation
  warning remains.
- Local source preview only; existing Docker stack was not rebuilt or replaced.
  V2.1 remains open for remaining evidence-label audits and gate review.
