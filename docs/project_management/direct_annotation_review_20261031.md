# Direct annotation and replacement compatibility results — 31 October 2026

## Direct gene-link trial

Rechecked every pending source token using the existing strict NCBI reconciliation
rules and the hash-verified official human gene reference downloaded on 31 October
(upstream Last-Modified 30 October). Started from the candidate already containing
the five SMN-AS1 links. No additional approved gene links were found.

The trial required exact current symbols, recognized gene types, explicit Ensembl
cross-references, local target presence, chromosome agreement and consistency
with supplied stable IDs. It preserved all prior accepted audit rows, rebuilt
the bridge and applicability/structural review tables, and ran all implemented
quality checks. No guessed aliases or gene projection from region overlaps were
used. This is an isolated technical candidate, not an accepted scientific release.

The 3,673 remaining audit tokens break down as follows (these are tokens, not
disjoint variant counts):

| Diagnostic | Tokens |
|---|---:|
| Descriptive/missing annotations absent from exact NCBI symbol lookup | 2,431 |
| Non-gene entity applicability, including one description-class token | 1,191 |
| No explicit Ensembl cross-reference | 41 |
| NCBI chromosome conflict | 4 |
| Ambiguous NCBI symbol | 3 |
| Remaining explicit symbols absent from current NCBI reference | 2 |
| Existing identifier/chromosome conflict | 1 |

Quality result: **11 pass, one GTEx warning, one ClinVar failure**. Candidate
coverage remains **2,894/49,981 unresolved (5.790200%)**; 395 further complete
variants would be needed for the unchanged 5% gate. Previous five candidate
SMN-AS1 links remain included. No serving or active gate change occurred.

## Completed historical-replacement compatibility investigation

The preceding requested investigation covered **191 relationship entries across
182 variants and 30 old GeneIDs**. Of those entries, 58 have a source-record
update date before retirement and 133 on or after retirement. A record update
date does not date each gene annotation and cannot by itself approve compatibility.

All 86 entries with a local replacement Ensembl target have overlap with at least
one recorded same-chromosome variant bound. The comparison preserves exact,
inner and outer bounds and target coordinates in the exported evidence. This is
geometric context, not proof of old/new gene equivalence or biological effect.
The other 105 entries have no replacement target in the current local dimension.

Crucially, **none of the 191 replacement source symbols matches a pending legacy
gene token on the same variant**. Those historical replacements belong to the
richer XML relationship list. Adding their targets cannot satisfy the current
complete-token metric without changing its definition. No replacement gene link
was applied. Quality was also rechecked after this analysis and remained failed.

## Evidence and next decision

Direct audit and quality: `evidence/direct_annotations_20261031/`.
Replacement chronology/loci: `evidence/replacement_compatibility_20261031/`.
Raw candidates remain under `.tools/direct-annotation-20261031/` and
`.tools/replacement-compatibility-20261031-v2/`.
Reproduction helpers: `.tools/review_direct_annotations.py` and
`scripts/review_replacement_compatibility.py`.

This establishes a limitation of the current completeness rule: most unresolved
tokens are incomplete descriptions or non-gene entities. Repeated exact-reference
matching cannot supply a justified conventional gene link for them. The remaining
work is source-specific adjudication of the small explicit-symbol exception set
and a scientific decision on the structural/non-gene representation and successor
gate. No change to that contract, denominator or threshold is implied here.
