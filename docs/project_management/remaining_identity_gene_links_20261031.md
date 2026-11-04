# Remaining identities and gene-link candidate — 31 October 2026

## Result

Investigated the **461 variants / 582 remaining relationship issues** using a
fresh official NCBI human gene reference. In a new isolated candidate, **51 more
identity entries** are technically resolved, clearing all remaining identity
issues for **38 variants**. **423 variants / 531 entries** still require review.
These counts concern source identities, not conventional gene-link completeness.

Five exact-token **SMN-AS1 → ENSG00000285204** gene links were tested in separate
candidate Gold tables. They complete only **one additional variant**, because
the other variants still have unresolved tokens. Full implemented candidate
quality checks report **2,894/49,981 unresolved (5.790200%)**, 11 pass, one warning,
one failure. The unchanged 5% gate still fails; **395 further complete variants**
would be needed even if this candidate were independently accepted.

The active/retained result remains 2,895 unresolved. Neither candidate is
published, scientifically approved or activated. Thresholds and denominators
are unchanged, and no structural/non-gene descriptions were counted as genes.

## Authoritative evidence and correction rule

Downloaded NCBI's official `Homo_sapiens.gene_info.gz`, restricted to exact human
taxonomy 9606 with unique GeneIDs. Receipt: retrieved **2026-10-31 08:46:32 UTC**,
Last-Modified **2026-10-30 09:28:22 GMT**, SHA-256
`d4c215ec6ae6c5922611ce3cfea9b5f899b547ee96d820b0a71b769d1c345b95`.
The original sandbox download failed DNS resolution; the authorized elevated
retry succeeded. This is a new reference snapshot, not a new ClinVar release.

For symbol-only conflicts, require the **explicit source GeneID** to exist in
this human reference; the submitted symbol must be its exact current symbol or
an explicitly listed synonym, any supplied HGNC ID must agree, and chromosome
and entity type must equal the pinned NCBI record. A synonym is corroboration
of an already explicit stable ID, never a symbol-only lookup or an inferred
replacement. Raw attributes, prior reasons and evidence remain preserved.

No chromosome/HGNC conflicts, missing/retired IDs or reference-history replacement
candidates are overridden by that rule. The 51 corrections remain technical
candidate annotations, with no effect approval or gene-quality credit.

NCBI documents nonsynchronous nomenclature updates, nonunique symbols and
GeneID/history-based investigation in its
[Gene FAQ](https://www.ncbi.nlm.nih.gov/sites/books/NBK3840/).
The reference receipt, old/new candidate hashes and row-level corrections are
retained; source chronology and consumer applicability still need independent
review before activation.

## Gene-link work performed

Searched every pending legacy source token for matching XML token/GeneID pairs,
recognized gene types, explicit NCBI Ensembl cross-references and targets already
present on the same chromosome in the local gene dimension. This generated six
unique-target token candidates. They are candidates, not an allowlist.

- Five SMN-AS1 entries have corroborated candidate XML identities and an explicit
  current Ensembl target, ENSG00000285204. The isolated gene-link trial accepts
  only original `unresolved_symbol` audit tokens with identified XML context and
  one local target. The original descriptions and fact population are retained.
- LOC101927023 has a possible ENSG00000251076 target but its identity conflict
  remains unresolved. It was **not applied** to the candidate gene bridge.
- No descriptive counts, named subsets, biological-region entities, overlaps or
  nearest genes were turned into conventional gene assignments.

The trial rebuilt applicability tables and structural token-count review using
the candidate audit, then ran every implemented quality check. This tests the
coverage/integrity effect of the five links; it is not proof of scientific or
clinical validity or a full Airflow/ML pipeline acceptance run.

## Remaining issue entries

| Remaining reason | Entries |
|---|---:|
| Symbol conflict without sufficient corroboration | 262 |
| GeneID absent from pinned reference | 247 |
| HGNC conflict | 15 |
| Chromosome conflict | 7 |

These are entry counts across 423 variants; the groups are not disjoint variant
counts. Prior history findings for the 247 missing entries remain retained:
191 replacement candidates and 56 discontinued-without-replacement entries.
No replacement has been applied. Nomenclature, retirement and locus issues must
be distinguished from genuine lack of a complete conventional gene annotation.

## Validation and artifacts

72 population/reconciliation/NCBI/applicability regression tests passed. Ruff
passed for the new investigator. Candidate assertions verify retained cardinality,
preservation of all nonidentity source columns, unchanged prior candidate hash,
unassessed effects and no context quality credit. The candidate quality report
is a measured failure, not a waived result.

Review [identity summary](evidence/remaining_identities_20261031/summary.json),
[entry audit](evidence/remaining_identities_20261031/remaining_identity_audit.csv),
[gene-link trial](evidence/remaining_identities_20261031/gene_link_summary.json), and
[quality report](evidence/remaining_identities_20261031/gene_link_quality_report.json).
Full raw references/candidates remain in `.tools/identity-followup-20261031/`.
Reproducible investigator: `scripts/investigate_remaining_identities.py`.
The isolated gene-link trial helper is retained as
`.tools/test_followup_gene_links.py`; run from repository root using `runpy`.

The next review can assess these new reference-bound corrections and the five
links, then adjudicate remaining IDs/loci and the structural/non-gene consumer
contract. Clearing the legacy gate requires genuine complete gene links; identity
corrections and a successor gate cannot silently substitute for that result.
No serving data, scheduler, active contract, model or cloud deployment changed.
