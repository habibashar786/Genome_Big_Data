# Source annotation contract — review packet

Prepared 2026-10-23. **Draft only; existing gene-link gate remains blocking.**
The user authorized preparation for review, not activation. The normative
proposal is `contracts/source_annotation_policy.draft.json`.

Technical review update: the user subsequently authorized contract, migration
and QA reviews. Findings, bounded SQL rollback checks, 67 focused tests and the
specific pending scientific decisions are recorded in
`docs/project_management/source_annotation_technical_review.md`. This does not
activate the contract or constitute production migration/release acceptance.

## Why this change is proposed

The current metric asks every variant to resolve fully to conventional genes.
ClinVar also supplies descriptive lists and biological-region entities. A
12-record XML probe exposed 390 relationships, of which 209 were classified as
biological-region entries in the pinned NCBI reference. This sample motivates
the design; it does not establish whole-population completeness or suitability.
The retained result remains 2,895/49,981 unresolved (5.79%).

Separate four decisions: whether the source was captured completely; whether
each entity is identified; whether a consumer supports that entity/relationship;
and whether an independently supported biological effect is established.
None of the first three implies the fourth.

## Proposed records

Use an additive run-scoped variant annotation table, plus a one-to-many typed
relationship table. Keep current facts, bridge, audits and original source text.

| Record | Required fields and invariants |
|---|---|
| Variant annotation | run ID; variant key; VariationID; VCV accession/version/update date; record shape; raw XML hash/location; retrieval time; summary snapshot hash; summary/XML alignment decision; GRCh38 chromosome/locations; source entry count; capture status |
| Source relationship | annotation identity; source ordinal; raw symbol/GeneID/HGNC ID; raw Source/RelationshipType; pinned reference hash; classified entity type; identity status; optional exact entity key; mapping evidence; review state |
| Consumer decision | consumer/version; supported entity and relationship types; population manifest/hash; included/excluded/rejected counts; denominator; missingness rules; applicability decision/reviewer/date |
| Effect review | claim ID; relationship IDs; specific effect/uncertainty; independent evidence references; reviewer/date/decision; default unassessed |

Keys must prevent duplicate annotation identities and relationship ordinals.
Source entry counts must reconcile exactly to retained relationship rows.
Invalid/duplicate entries remain in the raw artifact and rejection audit; they
cannot disappear through deduplication. Null entity keys remain explicit failures
of identity acceptance, not successful matches. A source-empty list requires an
explicit status and does not assert that a variant has no effects.

## Proposed gate and denominator rules

All sealed variants remain in the all-variant denominator. All source list
entries remain accounted for. Proposed source/identity acceptance requires
100% accounting and zero unresolved identity conflicts, unsupported records,
silent drops or silent gene projections. Thus this proposal does not promise a
pass: acquiring XML may reveal additional unresolved entities.

Conventional-gene coverage is a separately reported metric, with applicability
strata and the original all-variant totals visible. Non-gene records are typed
entities, not conventional gene mappings. The current 1%/5% legacy metric and
its blocking behavior remain unchanged until a signed activation explicitly
approves successor gating. No automatic exemption follows from this draft.

Pin summary and XML releases independently. Verify exact variant identity,
build/chromosome and compatible location semantics (including inner/outer bounds).
Do not compare gene coordinates as variant coordinates. Counts matching a prose
description are supporting diagnostics, not proof of release alignment or of
biological completeness. Release mismatches require explicit reconciliation.

## Decisions requested from reviewers

| Review | Concrete decision | Current state |
|---|---|---|
| Data contract | Approve the all-variant XML scope, record fields, zero-conflict rules, reference/release reconciliation and typed non-gene handling | Pending |
| Independent scientific | Approve the distinction between source relationship, entity identity, consumer applicability and effect; specify permissible research consumers and exclusions | Pending |
| Consumer/migration | Approve each analytics/training/API/UI/export contract, database migration and rollback; no silent denominator change | Pending |
| QA | Approve full-population acceptance corpus, fault tests, migration rehearsal and evidence packet | Pending |

Every signed decision must name the reviewer, role, date, exact contract SHA-256,
reviewed artifact IDs, approved scope, limitations and unresolved blockers.
Rejection or revisions keep the legacy gate blocked. Approval of the design
alone does not approve an implementation, scientific effect or model promotion.

## Implementation and acceptance sequence after review

1. Acquire XML for the full sealed bounded variant population with rate limits,
   retry/backoff and retained request manifests. Missing/duplicate/unexpected
   IDs fail. No fixture or summary-only substitute is allowed.
2. Validate every supported record and relationship against pinned references;
   retain unsupported shapes, types, empty lists and conflicts explicitly.
3. Implement additive storage and consumer contracts; rehearse migration and
   rollback against isolated copies. Verify old serving hashes remain unchanged.
4. Exercise missing/truncated/malformed responses, HTTP errors, duplicate IDs,
   wrong build/chromosome, release drift, conflicting IDs, non-gene records,
   retired/unknown references, empty lists and consumer population changes.
5. Compare old and proposed metrics side by side over the full population.
   Obtain independent scientific and QA implementation decisions. Activation
   must explicitly identify which gate changes, why, and its rollback version.
6. Run a new isolated fresh acquisition → Silver → Gold → Spark → quality →
   analytics → training → MLflow → final verification. Required failures keep
   scheduling paused. Successful research execution does not promote a model.

## Rollback and current execution state

No active policy, database schema, source pipeline, consumer, model or schedule
was changed to implement this draft. A later migration must retain immutable raw
sources and the old bridge/audit outputs, support disabling the new reader and
restore the original gate without deleting history. Output/run IDs and policy
hashes must make old/new comparisons reproducible.

See `docs/project_management/clinvar_xml_gene_link_decision.md` for the bounded
probe, its limitations, 56-test result and retained quality failure.
