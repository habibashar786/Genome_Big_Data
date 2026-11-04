# Proposed scientific assessment rules and explicit-symbol investigation

Status: proposal for independent scientific review; effective=false. No active
contract, denominator, quality threshold, serving artifact or schedule changed.

## Findings

Investigated 51 explicit pending tokens across 47 variants and 39 distinct
symbols using the current downloaded NCBI human reference and hash-verified
approved HGNC records. Forty-one tokens lack explicit NCBI Ensembl cross-references;
four have NCBI chromosome conflicts, three ambiguous symbols, two absent current
symbols and one a pre-existing identifier/chromosome conflict. These variants
can also contain descriptive or non-gene annotations; the counts do not define
an exclusively gene-applicable population.

Only two symbol groups acquire a local Ensembl candidate through the independent
HGNC GeneID cross-check:

- RNR1: current exact-symbol lookup returns GeneIDs 4549 and 6052. The available
  ENSG00000211459 target cannot disambiguate those distinct entities by itself.
  Selecting the convenient target would conceal the ambiguity.
- SPRY3: GeneID 10251 has ENSG00000168939 locally, but the source/locus conflict
  remains. Require source stable IDs and all relevant GRCh38 loci to agree; do
  not force a preferred X/Y placement or override the existing conflict.

The other 37 symbol groups have no approved HGNC GeneID cross-reference target
present locally through this investigation. That is a limitation of the checked
references, not evidence that the entities do not exist. No new gene links are
scientifically justified by this check. The existing candidate remains
2,894/49,981 unresolved (5.790200%) with 395 further complete variants needed.

Full-population identity accounting was recomputed by joining technical candidate
states on exact (variant_key, source_ordinal) keys to the 508,451 original XML
relationships. It leaves **803 unresolved entries across 686 variants** (556
conflicting, 247 missing). This differs from 423 variants because that earlier
number covered only legacy-unresolved variants. No full-population identity pass
can be claimed from the subset results.

## Recommended contract

Use separate release gates for different scientifically defined outputs. Keep
all source variants in population accounting and retain the legacy metric beside
the new metrics. The rules below are a proposed research contract, not a clinical
classification algorithm or an automatic waiver of the current blocker.

| Gate / output | Proposed pass rule | Missingness and blocking behavior |
|---|---|---|
| Source archive and review dataset | 100% expected variants and source entries accounted for; hashes, identity, order, shape and raw provenance validated | Every rejected, empty, conflicting or unsupported record remains visible. Missing records, unexpected duplicates or silent drops fail this gate |
| Typed entity identity | Exact stable IDs with reference versions and provenance; every accepted entity passes type and locus checks | Conflicting/missing IDs go into a separate unresolved state. Zero unresolved entries may enter an **accepted identity** output; they remain visible in the review dataset |
| Conventional gene analysis | Every used relationship has an approved conventional-gene identity, explicit target and consumer-approved source relationship | No nearest-gene projection, arbitrary preferred gene, retired-ID substitution, or conversion of non-gene entities. Preserve all-population and eligible-population counts; absence is not zero burden |
| Structural context | Preserve variant assembly, coordinate accession, precise/inner/outer/display bounds, copy state where available, source relationship and all loci | Report overlap as geometry. Unknown endpoints, unsupported spans and multi-locus ambiguity remain unassessed or block the affected consumer |
| Non-gene context | Retain source-supported biological-region identity and its entity type | No conventional gene key required for a correctly typed region; this is not gene-resolution credit. Unknown/other types require a declared consumer policy |
| Effect or prioritization claim | Explicit claim, relevant functional/dosage/transcript/regulatory evidence, traceable sources and named independent review | Unassessed evidence cannot become pathogenicity, dosage sensitivity, causal target or model ground truth |

**Scope change requiring explicit approval:** a complete review dataset may contain
quarantined unresolved identities. This relaxes neither accepted-identity nor
gene-analysis criteria. It differs from the existing draft that globally blocks
on any unresolved relationship. Approve this separation only for research review
display/export if desired; it does not authorize retraining or full-platform
scientific acceptance. The measured 803 issue entries must stay visible and cannot
be removed to manufacture a passing denominator.

## Record-specific rules

1. **Gene-count descriptions and named subsets:** store reported count and named
   subset separately. Neither defines a complete gene set. Use complete, pinned
   source XML relationships for source-context representation, retaining each
   relationship type; conventional-gene use still requires entity, chronology,
   locus and consumer acceptance.
2. **Source-empty records:** represent source-empty explicitly after verifying
   record identity and source capture. They may pass source-capture accounting,
   but cannot count as gene-resolved, no-effect or benign.
3. **Biological regions:** represent exact stable entity IDs in an entity table
   with type=biological-region, without synthesizing a conventional gene key.
   Distinguish region identity from evidence that this variant changes its
   function, target-gene regulation or phenotype.
4. **Structural variants:** retain uncertainty in boundaries and copy state.
   For effect assessment, review genomic content, dosage evidence, transcript
   disruption where relevant, population/case evidence and inheritance as
   applicable. Do not derive effect from the number of overlapped genes.
5. **Retired GeneIDs:** store old ID, replacement candidate, retirement date,
   old/current source versions and locus evidence. A redirect is provenance;
   any analytical substitution requires a documented equivalence decision.
6. **Multiple loci, IncludedRecord and haplotypes:** retain original locus and
   component grain; do not inherit classification or effect across records,
   choose a preferred locus without justification, or invent parent intervals.
7. **Explicit symbols without cross-references:** retain pending state and the
   checked reference versions. A GeneID-backed entity may be valid even when
   the local Ensembl bridge cannot represent it. Adding another gene identifier
   namespace requires an explicit schema/consumer contract, not a fabricated
   Ensembl ID or an unreviewed expansion of the gene dimension.

## Scientific basis

ClinVar's definitions distinguish asserted-but-not-computed relationships from
computed within/overlapping-gene relationships; the proposed contract preserves
those source distinctions rather than equating them with functional effects.
[NCBI ClinVar properties](https://ncbi.nlm.nih.gov/clinvar/docs/properties/).

The ACMG/ClinGen constitutional CNV recommendations assess several evidence
categories, including genomic content, dosage sensitivity, functional effect,
case/control evidence and inheritance. They support requiring more than interval
overlap for an effect interpretation. This proposal does not implement their
clinical scoring system or assign clinical classifications.
[ACMG/ClinGen consensus paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC7313390/).

NCBI represents non-genic functional elements with biological-region Gene
records. Their distinct type supports a typed entity representation; it does
not establish variant-specific effects.
[NCBI RefSeq Functional Elements](https://www.ncbi.nlm.nih.gov/refseq/functionalelements/).

## Decisions and implementation needed

Ask an independent reviewer to approve/reject/revise: (1) the review-output versus
accepted-identity separation, (2) entity/relationship types permitted in each
consumer, (3) explicit missingness and eligible-population definitions, (4)
coordinate/release equivalence rules, and (5) exact successor-gate scope. Record
named decisions and restrictions bound to this proposal and the evidence hashes.

After approval, implement versioned entity/context outputs and per-consumer
validation; test complete accounting, unknown types, missing identities, mixed
gene/region records, uncertain bounds, empty analytical populations and rollback.
Run the full 49,981-variant population through both old and new metrics and
publish their comparison. A review-only release may become eligible under an
approved successor gate; gene-based analytics and model use retain their own
blocking conditions. No passing result is asserted in advance.

Evidence: [symbol-by-symbol investigation](evidence/assessment_rules_20261031/explicit_symbol_investigation.csv),
[all explicit exceptions](evidence/assessment_rules_20261031/explicit_token_queue.csv),
and [measured full-population impact](evidence/assessment_rules_20261031/measured_impact.json).
