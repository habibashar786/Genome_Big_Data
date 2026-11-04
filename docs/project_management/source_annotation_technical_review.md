# Source annotation technical review — 2026-10-23

## Decision and boundary

Technical contract review completed with the design findings below addressed.
The storage prototype passed a bounded PostgreSQL transaction/rollback drill;
focused QA passed 67 tests. **Production migration, whole-population QA,
independent scientific review and successor-gate activation remain pending.**
Reviewer: Codex automated technical review. This is not independent scientific
or independent release QA approval. The legacy gene-link gate remains blocking.

## Findings and disposition

| Finding | Resolution / remaining boundary |
|---|---|
| Isolated surrogate keys may collide with live keys | Composite run_id/variant_key and separate manifest; two runs reusing key 1 tested successfully |
| Row constraints cannot enforce capture completeness | Explicit validate_capture function checks population counts, relationship counts and contiguous ordinals; incomplete import rejected |
| Count equality cannot prove exact source population | Contract requires exact VariationID set and population hash before atomic publication; application validator still required |
| Deduplication could hide malformed source entries | Retain raw ordinals/attributes and rejection audit; no silent deduplication; duplicate ordinal rejected |
| Vocabulary and coordinate checks were underspecified | Require reviewed relationship vocabulary, variant-level GRCh38 bounds and release reconciliation; source validator still required |
| Identity could be mistaken for effect or gene credit | Prototype prohibits quality credit and effect approval; both writes rejected; separate append-only effect reviews required |
| Consumer compatibility was assumed | Explicit matrix below; no existing reader changed |

The SQL is a staging prototype, not a production migration. It does not modify
bootstrap SQL or existing tables. Its JSON provenance placeholders still need
application checks for every required field and artifact hash. Prototype count
validation cannot substitute for source/reference validation or signed reviews.

## Consumer compatibility review

| Inspected consumer | Current behavior | Required before activation |
|---|---|---|
| analytics/views.py | Uses bridge_variant_gene when present; distinct variant counts | Separate typed-source summaries; no fan-out or silent denominator change |
| api/routers/variants.py | Joins scalar fact_variant.gene_key to dim_gene | Explicit multi-entity presentation; no non-gene scalar projection; API/UI equality tests |
| ml/feature_engineering.py | Reads subjects and subject mutation/expression, with fallback tables; not ClinVar lists | Keep overlaps out of subject features; verify input/cohort hashes and missingness; approve any changed feature scientifically |
| UI/exports | No typed-annotation reader introduced by this draft | Versioned provenance, entity/relationship types and empty/conflict/unsupported states; integration tests pending |

## Specific independent scientific decisions

Every decision below is pending. Record a named reviewer, approve/reject/revise,
date, rationale, approved scope, evidence IDs and the exact contract SHA-256.

| ID | Decision needed | Required evidence and consequence |
|---|---|---|
| SCI-01 | Is separation of source completeness, entity identity, consumer applicability and biological effect scientifically appropriate? | Full-population strata and examples; no effect certification implied |
| SCI-02 | Which Source/RelationshipType combinations may be displayed or analysed, and under what labels? How are submitted-but-not-computed assertions handled? | Reviewed vocabulary/counterexamples; calculated overlap never implies causation |
| SCI-03 | Which entities qualify for each gene consumer, and how should biological-region, other/unknown, retired and conflicting records be handled? | Pinned reference evidence; no automatic gene projection or denominator exemption |
| SCI-04 | What release, chromosome and inner/outer location-bound evidence is sufficient to reconcile summary, VCV and current references? | Mismatch corpus and stable-ID conflicts; matching counts alone insufficient |
| SCI-05 | Are consumer populations, denominators and missingness rules valid, especially subject-level ML? | Consumer manifests and cohort/callability review; absent annotation cannot become zero biology; GTEx replacements require separate equivalence evidence |
| SCI-06 | May successor gates replace the legacy blocking metric for research execution, with which exclusions/restrictions? | Full-population side-by-side results, retained legacy 1%/5% metric, scientific and QA implementation decisions; explicit activation decision |

Any biological-effect claim needs an additional claim-specific independent
evidence review. SCI-01–06 do not approve clinical utility or model promotion.
The 12-record probe does not establish population acceptance.

## Completed verification

67 focused tests passed across the VCV probe, gene reconciliation, NCBI
reconciliation, applicability and analytics suites. JUnit evidence is retained
at `.tools/contract-review-20261023-tests.xml`.

`scripts/review_source_annotation_sql.py` executed the draft DDL and bounded
constraint checks inside BEGIN/ROLLBACK against local PostgreSQL. Valid capture,
source-empty capture and run isolation passed; duplicate, orphan, quality-credit,
effect-approval, missing identity evidence and incomplete-capture writes failed
as expected. A subsequent pg_namespace query found zero draft schemas.

## Open acceptance work

Implement exact-set/hash and provenance validation; acquire/validate the full XML
population; exercise wrong-build/location/release cases and entity conflicts;
complete production migration/backfill/rollback against an isolated database copy;
test interrupted imports and atomic publication; verify every consumer and UI;
produce side-by-side gate results; obtain independent scientific and QA release
decisions. These are open gates, not completed checks.

No live fact/bridge changes, production migration, schedule enablement, fresh
pipeline run, analytics rebuild, training, tracking or model promotion occurred.
The active policy and previous failure evidence remain intact.
