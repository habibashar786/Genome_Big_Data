# Full-population XML and isolated migration review — 2026-10-24

## Outcome

Full sealed-population XML acquisition and technical validation completed.
The isolated committed migration/backfill/rollback rehearsal passed. Scientific
and source-contract acceptance **did not pass**: explicit unresolved cases below
remain. The original gate still fails at 5.79%, and fresh v1–v9 schedules were
verified paused after the rehearsal. No analytics/training/MLflow run occurred.

## Population and validation evidence

Population: all 49,981 retained fresh-v8 Gold variants, not just the previously
unresolved subset. 250 hash-pinned batches contain 2,658,478,829 XML bytes.
Every requested VariationID was returned exactly once; no missing/unexpected
IDs, cross-batch duplicates or terminal batch failures. Acquisition resumed
from verified batches with three concurrent requests and a shared limit of two
request starts per second. The initial sequential worker was stopped for that
restart; no failed task/run histories were deleted.

The source summary is retained from October 23 while XML was retrieved October
24. This is not a synchronized upstream release: release reconciliation remains
an explicit requirement for all records, even where coordinates match.

| Measurement | Result |
|---|---:|
| Classified SimpleAllele records with relationships captured | 49,746 |
| Source-empty supported records | 111 |
| Unsupported records | 124 |
| Extracted supported-record relationship entries | 508,299 |
| Exact technical reference identities matched | 506,785 |
| Identity conflicts / missing reference identities | 1,267 / 247 |
| Variants with conflicting/missing relationship identities | 1,065 |
| Biological-region relationship entries | 302,687 |
| Duplicate relationship entries detected | 0 |
| Variants requiring coordinate-equivalence review | 3,191 |
| Variants requiring release-alignment review | 49,981 |

The 508,299 count excludes relationships in unsupported record shapes; it is
not a claim that every possible relationship in the XML was normalized. Of the
124 unsupported records, 123 are IncludedRecord/SimpleAllele and one is a
classified haplotype. They are retained by identity and raw source hash with
unsupported status. Current contract scope supports ClassifiedRecord/SimpleAllele
only; extension must preserve component versus classified-variant semantics.

Technical identity matches compare exact GeneID, symbol, source chromosome and
supplied HGNC ID to the pinned human NCBI reference. They do not approve effects,
gene-model applicability or reference-release equivalence. In particular 2,557
technically identified entries of other/unknown type remain scientifically
unestablished. No entity was projected into the gene bridge.

Coordinate flags use exact variant-level start/stop comparison. Inner/outer
bound representations and unsupported records can trigger review; these 3,191
flags are not all proven biological coordinate errors. No gene coordinates
were used as variant coordinates.

## Migration/backfill/rollback rehearsal

Dedicated database: `genomeflow_xml_review_20261024`. It contains an isolated
49,981-row baseline copied from retained Gold, not a clone of the full running
platform database. The draft schema was committed, followed by a committed
backfill of 49,981 annotation rows and 508,299 relationship rows. Exact
variant-key/VariationID set equality, manifest cardinality, relationship counts,
ordinals, zero credit and unassessed effects were verified.

Rollback then committed removal of only `source_annotation_review` in that
dedicated database. The schema is absent; the isolated baseline remains for
inspection. Its SQL row fingerprint was identical before migration, after
backfill and after rollback: `bcb6645cc9d4d05ceec14e503fda151f`.
Input Parquet artifacts are separately pinned by SHA-256 in the evidence packet.
This is a genuine committed rehearsal, but does not prove production grants,
service failover, full database restore or live consumer compatibility.

## QA findings and corrections

1. Windows CSV newline translation created blank COPY rows. PostgreSQL rejected
   the initial baseline load, leaving zero accepted rows. CSV now uses explicit
   LF line endings; the regression test asserts no carriage returns. Recovery
   required explicit empty-baseline mode and guards for no annotation schema
   and no unexpected public tables. Backfill and rollback then succeeded.
2. Bronze contains acquisition-receipt JSON beside Parquet. The validator now
   explicitly reads Parquet files only; a regression fixture includes the JSON.
3. An empty relationship population needed stable output columns. The validator
   now handles source-empty fixtures and still requires release review.
4. Unsupported shapes, identity conflicts and coordinate ambiguity are retained
   as review findings; they were not converted into success or dropped.

Final focused suite: **77 passed**, including truncated/missing/duplicate/
unexpected XML responses, composite status, raw vocabulary and duplicate-entry
retention, CSV transfer, identity conflicts, empty records, hash tampering,
reconciliation and analytics. Raw JUnit: `.tools/population-20261024-qa-final.xml`.
Hashes of 100 live data/control files matched before and after rehearsal.
The unchanged legacy quality check was rerun read-only and still fails at 5.79%.

## Independent scientific review packet

The [evidence packet](evidence/population_xml_20261024/scientific_evidence_packet.json)
pins source batches, output artifacts, queues, bounded examples and migration
evidence. All six reviewer decisions are unsigned. No automated review is
represented as independent scientific approval.

| Decision | Population-specific evidence / action needed |
|---|---|
| SCI-01: source integrity versus biological completeness | Approve or revise the separation; decide handling of 111 source-empty and 124 unsupported records without removing them from accounting |
| SCI-02: permitted source relationships | Review nine observed Source/RelationshipType combinations, including submitted assertions and upstream/downstream links; approve an explicit vocabulary and labels |
| SCI-03: entity applicability | Review 302,687 biological-region entries, other/unknown types and the 1,514 identity-conflict/missing entries across 1,065 variants; no automatic gene projection |
| SCI-04: release/coordinate equivalence | Reconcile October 23 summary and October 24 XML, pinned references and 3,191 strict coordinate flags; decide valid bound and IncludedRecord/component semantics |
| SCI-05: consumer populations and missingness | Approve inclusion/exclusion rules and denominator disclosure; preserve subject/cohort expression and mutation inputs; no annotation absence interpreted as zero biology |
| SCI-06: successor-gate activation | Review full results and the still-failing legacy metric; design approval alone cannot activate a replacement gate or resume training |

Local unsigned queues:

- `.tools/population-xml-20261024/scientific_variant_queue.csv`: all 49,981 variants.
- `.tools/population-xml-20261024/identity_conflict_queue.csv`: 1,514 relationship entries.
- `.tools/population-xml-20261024/unsupported_shapes.json`: all 124 unsupported identities.

## Remaining before acceptance

Extend and test IncludedRecord/haplotype handling under a reviewed contract;
resolve or independently adjudicate reference conflicts and missing IDs; validate
release and coordinate equivalence; implement/verify consumer-specific contracts
and full publication/failure recovery checks. Obtain named scientific and
independent QA implementation decisions before activating a successor gate.
Live migration, full production clone recovery, public release and model
promotion were not performed or approved by this rehearsal.

Reproducible commands are implemented in `scripts/validate_population_xml.py`,
`scripts/rehearse_population_migration.py` and
`scripts/prepare_population_scientific_packet.py`. Large/raw artifacts remain
under ignored `.tools/`; bounded evidence is retained in the project evidence folder.
