# Consumer/API/UI compatibility review — 2026-10-24

## Outcome

Read-only consumer invariance, an opt-in review API, and the corresponding UI
prototype passed the compatibility checks below. The [updated scientific packet](evidence/context_consumer_compatibility_20261024/scientific_evidence_packet.json)
links the unchanged earlier migration and scientific evidence. All scientific
decisions remain unsigned. **The existing gate remains blocked; all nine fresh
schedules remain paused.** No production deployment, model fit, MLflow tracking
or accepted fresh-pipeline run occurred.

## Consumer comparison on actual retained data

An isolated Gold copy was compared before and after adding the full 49,981-row
annotation and 508,451-row context artifacts. These comparisons read results in
memory; they did not materialize new accepted analytics outputs.

| Consumer | Result |
|---|---|
| All eight analytics views | DataFrames equal; before/after hashes recorded for every view |
| Subject mutation/expression loader | All input DataFrames unchanged |
| Model features and outcomes | 1,742 × 24 feature matrix, feature order, labels and input-contract metadata unchanged |
| Cohort exclusions | Still 56 unavailable outcomes and 437 missing patient-expression cases; no silent cohort change |
| Legacy variant API | Identical 500-row response with and without the sidecars |

Typed source relationships are not consumed as gene bridge links, mutation
features, expression measurements or model effects. This proves the current
isolation boundary, not scientific approval for adding them to those consumers.

## Opt-in API and UI contract

Added read-only `/api/v1/evidence/variant-context/{variation_id}`. It is disabled
by default (503) unless `GENOMEFLOW_CONTEXT_REVIEW_DIR` and
`GENOMEFLOW_CONTEXT_REVIEW_MANIFEST_SHA256` explicitly pin a snapshot. A configured
`GENOMEFLOW_CONTEXT_REVIEW_LOCUS_SHA256` independently pins the companion
multi-locus evidence. Without that companion the old chromosome diagnostic is
labelled unavailable for locus review rather than asserted as a conflict.

The reader verifies manifest and artifact hashes, exact per-variant relationship
counts/ordinals, context scope/component identities and unapproved effect/credit
states. It uses a cached immutable snapshot keyed by directory and hashes;
it does not claim source freshness or accept updated artifacts under old pins.
Numeric IDs and bounded pagination are validated. Unknown IDs return 404;
invalid queries return 422; disabled/corrupt evidence returns 503 with no substitute.

The schema preserves raw source attributes, relationship context, identity reasons,
NULL identities and reference evidence. Gate-blocked/scientific-unapproved and
unassessed-effect/zero-credit states cannot be changed in valid responses.
Both loci are retained for multi-locus records; no preferred locus is chosen.

The Variant Explorer review panel is enabled only when
`VITE_CONTEXT_REVIEW_ENABLED` explicitly equals `true`; the normal build leaves
it disabled. It searches a separately pinned review population by VariationID
rather than attaching review records to unrelated serving rows. It displays
component IDs, source context, non-gene/missing identities, unresolved reasons,
unassessed effects, snapshot identity and pending approval. IncludedRecord
classification links do not become inherited classifications or parent effects.

Real TestClient API responses for IncludedRecord, haplotype, source-empty,
conflicting identity, multi-locus and paginated cases were saved as a hash-pinned
bounded UI fixture. React/client tests consume those actual payloads over mocked
fetch transport. This is not a deployed browser-to-container end-to-end test.
The reader uses pinned Parquet projections; it is not a live PostgreSQL reader.
The preceding migration rehearsal separately verified the SQL field roundtrip.

## QA findings and fixes

| Finding | Fix / validation |
|---|---|
| Missing gene joins left nonfinite values that fail JSON serialization | Normalize nullable gene-key dtype and serialize missing observations as JSON null; real 500-row response and all-null fixture pass |
| All-null object-typed gene keys could fail the join itself | Numeric nullable Int64 conversion with errors raised for invalid keys; many-to-one join validation prevents dimension fan-out |
| Significance punctuation was interpreted as a regex | Literal substring matching; a `[` query now returns a valid response |
| Removing component IDs could allow relabelling a relationship as a haplotype parent relationship | Reject haplotype parent context without explicit parent-relationship evidence/count; component/parent-conflation fixture fails closed |
| Stale or promoted API payloads could mislead the review panel | Client checks gate/approval/effect/credit states and request identity; stale replies ignored, prior evidence hidden while loading |
| Re-submitting the same failed VariationID did not trigger another request | Request attempt identity added; same-ID retry regression passes |
| Copy harness treated a Spark `.parquet` directory as a file, and used a relative root | Isolated copy uses file-only selection and absolute roots; failed attempts retained separately |
| Windows sandbox TestClient stalled | Stopped only the identified test processes and reran in the normal local environment; stalls were not counted as passing tests |
| UI assertion matched both record-shape and context cells | Scoped assertion to the record-shape description; accessibility test then executed successfully |

## Completed verification

- **40 Python tests passed** across API, context API and analytics regression suites.
- **46 frontend tests passed**, including ten new context-panel cases.
- Oxlint passed. Default and opt-in review builds both passed; neither was deployed.
- Automated axe check passed with contrast disabled in jsdom. Existing optional
  canvas warning remains; real-browser contrast, spoken output and responsive
  visual acceptance were not claimed.
- All 100 pinned live data/gate-control file hashes remained unchanged.
- All nine fresh schedules were verified paused after validation.

Raw evidence: `.tools/context-consumers-20261024-final/compatibility_receipt.json`,
`.tools/context-compat-20261024-tests-final.xml` and
`.tools/frontend-context-20261024-tests-final-v2.json`. Enabled review build is
isolated under `.tools/context-review-enabled-build-20261024/`; normal build
configuration was restored. Source and build hashes are in the execution receipt.

## Remaining independent review boundary

SCI-01–SCI-06 still require named independent decisions on interpretation,
IncludedRecord/haplotype and locus semantics, identity/replacement candidates,
source release/bounds equivalence, consumer populations/missingness and successor
gate activation. Technical compatibility does not resolve those decisions.

Before production use, also complete browser-to-service integration, real-browser
accessibility/visual review, deployment-specific performance/security/caching
checks and independent release QA. The current software prototype is reviewable;
the gene-link quality blocker has not been waived or replaced.

Follow-up: [browser integration review](context_browser_integration_review_20261024.md)
now records local browser-to-service validation, responsive visual and keyboard
checks, real-browser axe results and remaining acceptance limits. Its chained
scientific packet is the current review entry point; the gate remains blocked.
