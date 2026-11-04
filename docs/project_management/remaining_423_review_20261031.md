# Remaining 423 variants — follow-up investigation

All 531 remaining identity entries across 423 variants were checked against the
pinned approved HGNC reference, the freshly downloaded 30 October NCBI human
reference and retained explicit NCBI Gene history evidence. No additional
unambiguous identity correction or conventional gene link was established.
The output candidate has exactly the same SHA-256 as its input.

The investigation tested whether the 15 HGNC discrepancies were merely absent
NCBI cross-references: none satisfied exact approved HGNC GeneID, source symbol,
HGNC ID and current NCBI symbol agreement. Chromosome disagreements remain
unresolved; stable entity existence does not establish a variant relationship.

There are 284 remaining source/reference disagreement entries, 191 entries with
explicit historical replacement candidates, and 56 discontinued without a
replacement. Of the 191 replacement entries, 86 have replacement Ensembl targets
present in the local dimension. These are entry-level investigation leads,
not 86 distinct variants, approved links or complete variants. The exported
queue includes replacement IDs, retirement dates and local target IDs.

Replacement existence alone does not establish identity equivalence for the
retained source release, same-locus relationship, or biological equivalence.
No replacement was applied. The prior candidate's five SMN-AS1 links remain
isolated and unchanged.

All 13 implemented quality checks were rerun on that candidate: **11 pass,
one GTEx warning and one ClinVar failure**. Candidate conventional coverage
remains **2,894/49,981 unresolved (5.790200%)**, with 395 further complete variants
needed to reach the unchanged 5% threshold. The active retained baseline remains
2,895 unresolved. This was a quality recheck, not another source ingestion or
Airflow run. No new regression-test pass is claimed for this follow-up.

Evidence: [summary](evidence/remaining_423_20261031/summary.json),
[all remaining adjudications](evidence/remaining_423_20261031/remaining_adjudication.csv),
[quality recheck](evidence/remaining_423_20261031/quality_report.json).
The investigator is `scripts/review_remaining_423.py`.

The next substantive work is record-level chronology/locus adjudication of
historical replacements and approval of the structural/non-gene consumer
contract. Repeating exact-symbol reconciliation cannot supply complete gene
sets for descriptive annotations. Current evidence does not justify promising
that all remaining variants can be made conventionally gene-resolved.
