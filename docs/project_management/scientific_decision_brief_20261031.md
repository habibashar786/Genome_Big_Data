# Scientific decision brief — unresolved structural and non-gene annotations

Prepared 31 October 2026 for the bounded GenomeFlow research dataset. This is an
automated technical review and a set of proposed scientific decisions, not an
independent scientific sign-off. All reviewer/decision fields remain unsigned.

## Recommendation

Approve a typed **source-context representation** in principle, subject to the
decisions and implementation checks below. Do not mark structural overlap as a
gene effect, force non-gene entities into the conventional gene bridge, or exempt
records from the existing 5% gate. **Do not activate a successor gate yet.** The
strict identity requirement in the current draft still has unresolved exceptions.

This review matched the 31 October rebuilt population to the hash-verified
24 October XML artifacts by VariationID and checked the variant-key mapping,
source entry counts and relationship ordinals. It reviewed all **2,895** legacy
unresolved variants and their **452,968** XML relationship entries computationally.
It did not manually adjudicate 452,968 relationships, validate functional effects,
or download a new population. Input hashes were unchanged after preparation.

## What the records actually show

| Legacy unresolved class | Variants | Source-empty | Has identified conventional-gene XML context | Has a missing/conflicting XML identity |
|---|---:|---:|---:|---:|
| Descriptive or missing gene annotation | 2,431 | 111 | 2,318 | 780 |
| Non-gene entity applicability | 448 | 0 | 429 | 14 |
| Identifier or target unestablished | 11 | 0 | 8 | 4 |
| Identifier/chromosome conflict | 5 | 0 | 1 | 4 |
| Total | **2,895** | **111** | **2,756** | **802** |

The last two columns overlap; they are not a partition. Identified context means
an XML entry technically matches the pinned reference and has a recognized gene
type. It does not establish an Ensembl bridge target, complete variant coverage,
an eligible analytical population, or biological effect.

Descriptions comprise **2,432 tokens**, not 2,432 different variants: 1,339
named-subset descriptions, 981 gene-count-only descriptions, 111 missing markers,
and one unrecognized `PCDHB@` annotation. Counts and named subsets must not become
complete gene lists. The subset also includes **1,189 biological-region annotation
tokens** and **two `other` entity tokens**; these overlap descriptive and gene
annotations and are not additive variant counts.

Across the unresolved variants, XML identity states are 451,726 identified,
995 conflict and 247 missing entries. **802 variants** contain at least one of
the latter two states. Those XML issues differ from the five legacy conflict
variants because XML records contain many additional source relationships.

Of 452,968 XML entries, **452,650 are calculated `genes overlapped by variant`**.
The other eight source/relationship combinations total 318 entries. Retain these
distinctions rather than treating all relationships as direct variant–gene
effects. The full vocabulary and identity/type strata are exported.

All 2,895 unresolved records are ClassifiedRecord/SimpleAllele. There are no
IncludedRecord or haplotype records in this unresolved subset; those shapes
remain relevant to the complete 49,981-variant contract and cannot be dropped
from full-population acceptance.

Coordinate review finds 2,734 inner-bound matches, 159 exact start/stop matches,
one outer-bound match and one multi-locus record. Matching an inner/outer bound
does not establish an exact breakpoint. VariationID **2374** is the multi-locus,
source-empty case; retain every source locus and select no preferred locus.

Geometry-only findings are 1,265 copy-loss overlaps, 1,128 copy-gain overlaps,
seven deletion gene-span overlaps, four deletion partial overlaps and three
records with no gene overlap within the bounded review. Another 340 records are
outside that interval scope, and 148 have no structural-review row. The latter
two categories are unassessed by that bounded method, not evidence of no effect.

## Decisions prepared for an independent reviewer

### SCI-01 — Distinguish completeness, identity, applicability and effect

**Recommended response: approve the separation with restrictions.** Keep all
49,981 source variants and all raw relationships accounted for. Represent the
111 empty gene lists as `source_empty`, with verified record identity and explicit
missingness. Do not interpret them as zero biological relevance, fully resolved
genes, benign variants or a denominator exclusion.

Required return: approve/reject/revise the four independent states and the exact
empty-list disposition. Specify whether an empty list can satisfy source capture
while conventional-gene coverage remains unresolved. Acceptance requires exact
population accounting and visible missingness in every supported consumer.

### SCI-02 — Review source relationships and record shapes

**Recommended response: approve context display/export only for the nine observed
Source/RelationshipType combinations, preserving their raw labels.** Proposed
labels: calculated overlap, submitted overlap, submitted/calculated within-gene
context, submitted upstream/downstream proximity, and submitted assertion not
computed. None is an effect, causal gene, dosage-sensitive gene, drug target or
patient-specific observation by itself. Unknown combinations remain blocking.

Do not inherit a parent classification onto an IncludedRecord, combine haplotype
component genes into a parent effect, or synthesize parent coordinates. The
bounded unresolved subset cannot supply full-population shape acceptance.

Required return: sign the exact vocabulary restrictions in the companion decision
record, including submitted versus calculated provenance and component scope.
Acceptance requires full-population context and unknown-value regression checks.

### SCI-03 — Adjudicate entity identity and permissible gene assignment

**Recommended response: revise; permit typed non-gene context but withhold blanket
identity acceptance.** Preserve biological-region IDs and their evidence as typed
entities. Do not replace them with a nearby gene or a numeric `LOC` inference.
Hold `other`/unknown entities for consumer-specific review. Preserve all partial
gene relationships without calling the entire variant resolved.

The 802 variants with XML identity issues need named, version-bound adjudication.
Review the 995 conflicting and 247 missing entries against pinned HGNC/NCBI
history and source chronology. A historical symbol or replacement candidate is
explanatory evidence, not an automatically accepted mapping. Separately resolve
the 16 legacy identifier/conflict cases using explicit target evidence.

Required return: record-level approve/reject/revise decisions with old/new stable
IDs, reason, reference hash, locus and allowed consumer. A rejection must remain
accounted for; it cannot disappear from the denominator. No gene bridge write is
authorized by accepting a typed source entity.

### SCI-04 — Decide coordinate and release compatibility

**Recommended response: revise; retain coordinate uncertainty and require a
chronology decision.** Preserve inner/outer/display bounds with their own
semantics and all loci. Do not infer exact breakpoints, exon disruption,
haploinsufficiency or triplosensitivity from interval overlap.

Required return: identify source XML accession/version/date, summary and reference
versions and approved compatibility/reconciliation rules. Adjudicate VariationID
2374 without choosing a preferred locus. For effect claims, require variant and
transcript/exon evidence, endpoint/copy-state/callability information as relevant,
dosage or regulatory evidence and a defined research claim. A geometry pass alone
cannot satisfy those requirements. All 49,981 records retain release-alignment
review, including records outside this unresolved subset.

### SCI-05 — Specify each consumer's population and missingness

**Recommended response: approve a restricted source-context research design;
withhold approval for new analytical or model inputs.** The proposed matrix is:

| Consumer | Permitted proposed use | Restrictions / failure behavior |
|---|---|---|
| Review API/UI | Display exact source relationships, typed entities and review states | Snapshot-bound; missing/conflict/unassessed labels remain explicit; no invented score or effect |
| Research exports | Export raw provenance, bounds, typed context and decision states | Include rejected/unresolved counts and all-population denominators; no silent filtering |
| Existing analytics | Keep accepted conventional-gene inputs while review is pending | No mixed entity types or double counting; any changed gene-context view needs a separately approved population and metric name |
| Training / prediction | No new features or labels from these context annotations | No absence-to-zero conversion, patient linkage inference or retraining based on this review |

Required return: name each consumer, entity/relationship allowlist, denominator,
missingness/callability rules, rejected counts, empty-population behavior and
applicable restrictions. Required training changes need separate cohort and
scientific validation. Context identity is not a subject-level measurement.

### SCI-06 — Decide whether a successor gate may replace the legacy blocker

**Recommended response: revise and withhold activation now.** Keep the legacy
result **2,895/49,981 (5.792201%)**, 1% warning and 5% failure history. Source
context approval does not make 396 variants newly gene-resolved. A different gate
is a scientific contract change and must be explicitly accepted as such.

The current draft requires zero unresolved/conflicting/unsupported relationships.
It cannot be called passed while these identity issues remain; outside this
subset, full-population validation also retains its own exceptions. Do not relax
that requirement indirectly by calling unresolved entries excluded or reviewed.

Required return: approve/reject/revise the exact successor contract hash, research
scope, restrictions and transition criteria only after SCI-01–05 revisions,
full-population validation and consumer/migration QA. Then obtain the separate
release/activation authorization and rerun quality, analytics and pipeline checks.
Schedules, model promotion and biological-effect approval are separate decisions.

## Representative cases to start adjudication

| VariationID | Retained annotation | Proposed review treatment |
|---|---|---|
| 32105 | `subset of 53 genes: GJA5` | Named subset is incomplete; calculated overlap context may be displayed separately; no gene-effect assertion |
| 32153 | `subset of 149 genes: GJA5` | Same subset rule, plus a pending XML identity entry; no blanket acceptance |
| 33926 | `GJA5;LOC122128420` | Keep conventional gene and biological-region evidence distinct; no forced projection |
| 38295 | `LOC129388752;SLC30A10` | Partial deletion geometry does not establish regulatory or gene effect |
| 57319 | `NAIP;SERF1A;SMN-AS1;SMN1` | Resolve remaining identity/target evidence; complete-link status remains pending |
| 33504 | `TRH-GTG2-1` | Hold chromosome/identifier conflict for locus and chronology adjudication |
| 2374 | `-` | Source-empty with multiple loci; neither no biology nor a selected preferred locus |

The complete per-variant queue includes accession/version, raw XML hash,
provenance, identity issue counts, coordinate/geometry states and blank reviewer
fields. It is a prepared queue, not an individually approved case series.

## Authoritative interpretation references

NCBI documents biological-region Gene records for non-genic functional elements.
Their existence supports keeping these entities separate from conventional genes;
it does not validate the effect of a particular variant in this dataset.
[NCBI RefSeq Functional Elements](https://www.ncbi.nlm.nih.gov/refseq/functionalelements/)
(consulted 31 October 2026).

NCBI explains that gene symbols can differ across resources and are not required
to be unique; GeneID and gene_history support identity/history investigation.
That supports versioned adjudication rather than alias-only replacement.
[NCBI Gene FAQ](https://www.ncbi.nlm.nih.gov/sites/books/NBK3840/)
(consulted 31 October 2026).

## Review package and completion conditions

Start with [the unsigned decision record](evidence/scientific_decisions_20261031/decision_record.draft.json),
[review summary](evidence/scientific_decisions_20261031/review_summary.json), and
[all 2,895 variant decisions](evidence/scientific_decisions_20261031/variant_decision_queue.csv).
Full extracted relationship evidence stays under `.tools/scientific-review-20261031/`;
the artifact manifest pins it and the source inputs. The 16 legacy technical
exceptions and relationship strata are separate CSVs in the evidence directory.

Sign a new record, preserving this unsigned proposal. Bind decisions to exact
contract, evidence and population hashes, and give a named independent reviewer,
date, rationale and scope. Complete record-level revisions before asserting an
identity gate pass. Rehearse any accepted policy on the full sealed population,
compare legacy and successor metrics, verify consumer invariance or explicitly
approved changes, and preserve rollback evidence. This package authorizes no
runtime changes and claims no resolution of the existing gate.
