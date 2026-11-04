# IncludedRecord, haplotype and gap investigation — 2026-10-24

## Outcome

Added technical parser support for IncludedRecord/SimpleAllele and populated
haplotypes. Revalidated all 49,981 sealed variants against the retained 250 XML
batches. No new ClinVar acquisition or source-population change was required.
The active gene-link policy, gene bridge, serving assets and schedules are
unchanged. **The legacy gate remains blocked at its retained 5.79% result.**

This report supersedes the unsupported-shape and undifferentiated gap counts in
the [previous review](population_xml_migration_review_20261024.md); that report
and its artifacts remain historical evidence.

## Record support and safeguards

| Record shape | Variants |
|---|---:|
| ClassifiedRecord/SimpleAllele | 49,857 |
| IncludedRecord/SimpleAllele | 123 |
| ClassifiedRecord/Haplotype | 1 |
| Remaining unsupported shapes in this population | 0 |

There are now 508,451 extracted relationship entries, 152 more than the prior
pass. Of 49,981 records, 49,870 contain relationships and 111 remain source-empty.

IncludedRecord classification links are retained as raw XML. Their existence
does not grant an independent classification to the included variant. Haplotype
component ordinal, VariationID, AlleleID, gene relationships and locations are
retained separately. Component coordinates never become a synthesized parent
interval, and component gene relationships never imply parent effects. The
observed haplotype is VariationID 39353, with one SimpleAllele component.

Ambiguous containers, genotypes and empty/nested unsupported haplotype structures
remain unsupported in the parser. Fixtures test multiple components sharing a
gene so neither deduplication nor an invented parent relationship is introduced.
Support here means source representation, not approval for scientific consumers.

The inactive shape extension is
`contracts/source_annotation_shapes_policy.draft.json`. The previous draft and
active `gene_reconciliation_policy.json` remain unchanged. No production schema,
API/UI reader or model feature was switched to the new representation.

## Identity investigation

506,937 entries technically match the pinned NCBI reference. There remain
1,267 conflicting entries and 247 entries absent from that reference. Explicit
reason flags include 1,245 symbol conflicts, seven chromosome conflicts and
16 HGNC conflicts; reasons can overlap and are not additive variant counts.

All 39 distinct missing GeneIDs occur in official human NCBI Gene history:
30 have replacement candidates and nine were discontinued without replacement.
No replacement was applied. The downloaded history is a later reference than
the pinned source snapshot, so it is explanatory evidence, not a silent release
upgrade. The compressed history hash, retrieval date and exact records are in
the packet. [NCBI's Gene FAQ](https://www.ncbi.nlm.nih.gov/books/NBK3840/)
documents the role of gene_history in replacement-ID investigation.

HGNC cross-checks classify the 1,514 pending relationship entries as follows:

| Investigation class | Entries |
|---|---:|
| Previous HGNC symbol candidate | 622 |
| Current HGNC symbol, requiring conflict/release investigation | 311 |
| No unique HGNC GeneID record | 271 |
| Symbol not matched in HGNC | 289 |
| Alias-only match, not accepted | 21 |

These are diagnostic categories, not approved mappings. They do not resolve
cross-source identifier contradictions, reference chronology or model applicability.

## Coordinate investigation and QA correction

| Final review category | Variants |
|---|---:|
| Exact XML start/stop representation | 46,894 |
| Exact XML inner bounds | 2,948 |
| Exact XML outer bounds | 83 |
| Exact XML display bounds | 36 |
| Multiple source loci requiring grain/locus review | 19 |
| Component locations only; no parent interval asserted | 1 |

The initial shape-pass diagnostic called 19 records chromosome conflicts because
it compared all XML loci against one selected source row. Investigation found
38 corresponding Bronze rows: 18 X/Y pairs and one chromosome 9/20 pair.
Comparing every source locus to XML gives exact start/stop matches for all 19.
That establishes representation agreement, not permission to select or collapse
a locus. All source loci are retained in the companion investigation.

The validator now preserves duplicate-source locus context and labels it
multiple_source_loci_review. A regression test checks that no preferred locus
is selected. The executed full-pass artifacts retain their original diagnostic
states; the packet includes a hash-pinned companion refinement superseding the
19 conflict interpretations. The pre-refinement packet is preserved separately.

All 49,981 records still require release-alignment review. Inner, outer and
display-bound matches are not converted to precise breakpoint or effect claims.

## Scientific review packet and decisions

The [updated packet](evidence/population_shapes_20261024/scientific_evidence_packet.json)
contains source and derived hashes, NCBI history, HGNC categories, multi-locus
evidence and bounded examples. Six decisions remain unsigned:

- SCI-01: accept source/identity/applicability/effect separation and the explicit
  source-empty state.
- SCI-02: approve IncludedRecord and component semantics, source relationship
  vocabulary and display labels; no classification inheritance.
- SCI-03: adjudicate previous-symbol and replacement candidates, unresolved ID
  conflicts and non-gene applicability; alias-only evidence remains insufficient.
- SCI-04: approve reference chronology, inner/outer/display-bound treatment and
  multi-locus grain. Decide how the one haplotype may enter each consumer.
- SCI-05: approve consumer populations, denominator and missingness handling.
- SCI-06: approve any successor-gate activation only after implementation QA;
  no automatic replacement of the legacy metric.

Full unsigned local queues are under `.tools/population-shapes-20261024/`:
`variant_scientific_queue.csv`, `identity_investigation.csv` and
`coordinate_investigation.csv`. `multi_locus_investigation.json` retains all 38
source locus rows. Raw Gene history is under `.tools/population-shapes-history-20261024/`.

## Verification and remaining boundary

88 focused tests passed. They cover IncludedRecord links, haplotype component
separation, ambiguous/unsupported shapes, coordinate representations, multi-locus
handling, hash tampering, empty populations, CSV transfer, reconciliation and
analytics. All 100 pinned live/control file hashes remain unchanged; fresh
v1–v9 schedules were verified paused after this update.

The previous committed migration rehearsal covers the v1 artifacts only. New
relationship-context and diagnostic fields have not been migrated into SQL or
serving; the updated packet does not reuse the old migration result as proof
for these fields. No analytics rebuild, training, MLflow run, model promotion
or independent scientific approval occurred.
