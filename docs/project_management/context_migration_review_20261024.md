# Relationship-context migration rehearsal — 2026-10-24

## Outcome

The isolated v1→v2 migration, complete backfill, field comparison and rollback
passed. The new [scientific review packet](evidence/population_context_migration_20261024/scientific_evidence_packet.json)
records these results without approving scientific interpretation or gate activation.
The existing legacy gate remains blocked; no fresh analytics, training, MLflow
tracking, model promotion or production migration was performed.

## Executed rehearsal

Dedicated database: `genomeflow_context_review_20261024`. It was populated with
the actual retained v1 source-annotation artifacts: 49,981 annotation records and
508,299 relationships. The isolated v1 snapshot is retained for inspection.

Committed migration added `relationship_context`, `identity_reasons` and
`reference_evidence`. Historical v1 rows received explicit legacy_unreviewed
defaults rather than invented component context. A separate v2 run was then
committed with 49,981 annotations and 508,451 relationships from the extended
IncludedRecord/haplotype artifacts. Existing v1 rows were not overwritten.

Verification covered:

- Exact variant-key/VariationID population equality and source-entry/ordinal counts.
- Every relationship column compared against a separately copied expected table,
  including JSONB-normalized context and reference fields, NULLs and empty reasons.
- Every nonmissing v2 reference-evidence object matched the independently loaded,
  hash-verified NCBI reference by raw GeneID; missing IDs were absent there.
- Component ordinal, VariationID and AlleleID matched annotation provenance;
  component relationships could not masquerade as parent relationships.
- An interrupted manifest import rolled back without publishing a run.
- Five injected invalid cases were rejected: unknown scope, component/parent
  conflation, wrong component ID, missing reference evidence and lost conflict reasons.

Rollback committed removal of only the v2 run, context validation function,
new constraints and three new columns in this dedicated database. The original
v1 table definitions, manifest, annotation and relationship fingerprints matched
the pre-migration snapshot exactly. Post-rollback checks independently confirmed
one legacy-v1 run, 508,299 relationships, zero extended columns and zero context
validation functions.

This is a genuine committed migration/backfill/reverse migration, not merely a
transaction that never committed. It is still an isolated review database,
not a full production clone, consumer deployment or platform recovery drill.

## QA findings and corrections

| Finding | Correction and proof |
|---|---|
| GeneID was used as the reference lookup index and was absent from retained evidence JSON | Kept original JSON unchanged; independently joined all v2 evidence to the pinned reference by raw GeneID. Database checks also verify exact entity ID and symbol consistency. |
| Initial bulk validation exceeded the 120-second command limit | Cancelled the remaining isolated query, verified only the committed v1 run remained, vacuumed aborted rows in that isolated table, refreshed bulk-load statistics and used bounded 64 MB session work memory. The retry completed. No timeout was declared a pass. |
| Session SET output caused the resume guard to reject the expected v1-only result | Removed only the command-status line from parsed results; added regression tests for legitimate values and surfaced PostgreSQL errors. No guard bypass or baseline deletion was used. |

The first failed backfill, guarded recovery and successful retry remain distinct
outcomes. No running platform database was cancelled, vacuumed or migrated.

Final focused suite: **93 tests passed**, plus the five executed database
rejection cases, full backfill comparison and interruption/rollback assertions.
JUnit is retained at `.tools/context-migration-20261024-tests-final.xml`.
Raw migration/fingerprint/check receipts are under `.tools/context-migration-20261024/`.

A separate post-rehearsal check verified all 100 pinned live data/control file
hashes unchanged and all nine fresh schedules paused. The prior gate-control
code and failed data snapshot are unchanged; the retained quality result is 5.79%.

## Review status and remaining decisions

This supersedes only the prior packet's statement that the new context fields
had not been rehearsed in SQL. Its scientific findings remain unresolved:
identity conflicts/replacements, non-gene applicability, bound representation,
release reconciliation and multi-locus/IncludedRecord/haplotype interpretation.
The 19 first-row coordinate diagnostic flags still have the companion multi-locus
refinement; migration does not choose a preferred locus or alter that evidence.

SCI-01–SCI-06 remain unsigned. Independent scientific approval, consumer/API/UI
compatibility, production migration authorization and independent release QA
are not implied by this technical rehearsal. The legacy gate cannot be replaced
or scheduling resumed on the basis of this report.

Implementation: `data_modeling/source_annotation_context_review.sql`,
`scripts/rehearse_context_migration.py`, `scripts/finalize_context_review.py`
and `tests/test_context_migration.py`. The packet and execution receipt pin their
hashes and link the unchanged previous packet as review history.
