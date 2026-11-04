# Identity investigation and quality rerun — 31 October 2026

## Outcome

Investigated all **802 affected variants / 1,242 conflicting or missing XML
relationship entries** in the unresolved subset. An isolated candidate technically
resolves **660 entries**, leaving **582 entries across 461 variants** unresolved.
All identity issues are technically resolved for **341 variants** in that candidate.
These are source-entity identity corrections, not 341 complete gene-bridge fixes,
biological-effect approvals or independent scientific decisions.

The conventional quality gate was rebuilt and rerun separately against retained
Silver and pinned reference inputs: **2,895/49,981 unresolved (5.792201%), still
above 5%**. Checks: 11 pass, one GTEx warning, one ClinVar failure. No gene bridge
changes were justified by resolving these source-context symbol discrepancies.

## Applied technical rule

For original **symbol-only** conflicts, require an exact current NCBI GeneID,
one approved HGNC record for that GeneID, exact agreement of supplied HGNC ID
with both references, and an exact HGNC current or previous source symbol.
Existing chromosome/HGNC conflicts cannot use this rule. No alias matching,
fuzzy symbols, LOC-number inference, historical-ID replacement, gene projection
or functional-effect inference is applied.

The original XML attributes, reasons, reference evidence, entry ordinals and
component context remain unchanged. The candidate records the technical method
and resolved stable entity ID. NCBI evidence is retained in each relationship;
HGNC is hash-verified through its manifest. Original candidate inputs and sealed
review records are untouched. Representative accepted source symbols include
MT-ND1 (GeneID 4535), MT-RNR1 (4549) and MT-CO1 (4512), where authoritative
stable IDs agree despite nomenclature differences.

NCBI documents that nomenclature updates do not propagate simultaneously across
resources, symbols need not be unique, and gene_history records replacement-ID
information. This supports the narrow identity rule and separate history review;
it does not establish downstream biological equivalence.
[NCBI Gene FAQ](https://www.ncbi.nlm.nih.gov/sites/books/NBK3840/).

## Remaining entries

| Reason | Entries | Disposition |
|---|---:|---|
| Symbol evidence insufficient under exact rule | 313 | Retain conflict; no alias-only or guessed mapping |
| HGNC contradiction | 15 | Hold for reference/source chronology adjudication |
| Chromosome contradiction | 7 | Hold for locus-aware adjudication |
| Missing current GeneID with history replacement candidate | 191 | Retain candidate ID in audit; do not substitute automatically |
| Missing current GeneID discontinued without replacement | 56 | Retain explicit missing identity; no invented target |

Counts are relationship entries, not distinct GeneIDs or disjoint variant groups.
The retained NCBI compressed history file hash was verified before its human
records were queried. It is later evidence than the source snapshot, so its
replacement candidates remain unapplied. Remaining symbol conflicts may have
different correct resolutions; this report does not classify all 313 as errors
in the source or all as unresolvable.

## Verification and artifacts

- 89 population/reconciliation/NCBI/structural/applicability regression tests pass.
- Ruff passes for the new investigation helper.
- Candidate comparison confirms exactly 660 identity-state corrections across
  452,968 retained unresolved-subset relationship entries; original nonidentity
  columns are equal, all effect states remain unassessed and quality credit is false.
- Before/after hashes confirm retained investigation/reference inputs unchanged.
- Full implemented conventional quality checks reran on newly rebuilt Gold,
  with report and input/code hashes retained. This is not an Airflow acceptance
  run, fresh-source acquisition or a successor-gate pass.

Review [entry-level adjudications](evidence/identity_investigation_20261031/identity_adjudication.csv),
[identity summary](evidence/identity_investigation_20261031/summary.json), and
[quality report](evidence/identity_investigation_20261031/quality_report.json).
The complete isolated candidate is
`.tools/identity-investigation-20261031/candidate_relationships.parquet`.
Its SHA-256 is pinned in the summary. The new helper is
`scripts/investigate_context_identities.py`; it refuses to overwrite its output.

## Next dependency

Independent review can now examine these 660 evidence-supported identity
corrections and concentrate on the remaining 582 entries, release chronology and
consumer applicability. Update SCI-03 against the new candidate hash rather than
editing previously sealed decisions. Candidate identity resolution alone does
not satisfy SCI-04–06 or replace the legacy 5% gate. No contract activation,
serving publication, schedule change, retraining or model promotion occurred.
