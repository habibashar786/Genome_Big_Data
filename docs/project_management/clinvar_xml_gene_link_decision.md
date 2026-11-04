# ClinVar XML gene-link investigation — 2026-10-23

## Outcome

The blocker remains open. A read-only recheck of retained fresh-v8 Gold still
fails variant gene-link quality at 5.79% (2,895/49,981). No fresh pipeline was
triggered, no model was trained/tracked, and no policy or serving data changed.
All fresh v1–v9 schedules were verified paused in Airflow metadata.

At least 396 additional variants would need complete accepted links to reach
the existing 5% threshold with this denominator. The retained review buckets
are 2,431 descriptive/missing annotations, 448 non-gene applicability cases,
11 identifier/target cases and five identifier/chromosome conflicts. Fixing
the last two buckets alone cannot close this gate.

## New source evidence

Fetched 12 public VCV records through the official NCBI EFetch endpoint using
`db=clinvar`, `rettype=vcv`, `is_variationid=true`. The explicit variation-ID
flag matters: the initial request without it returned an empty set, not
evidence that these variants were absent. Raw XML is retained locally.

The XML contains complete source gene lists for the sampled descriptions:
32105 has 53 entries, 5546 has 17, 31956 has 102, 32650 has 44 and 32153 has
149. These counts agree with their retained descriptive counts. This is a
source-list observation, not acceptance of every entry as a conventional gene.

Across all 12 records, 390 relationships were returned:

| Source relationship | Count |
|---|---:|
| calculated: genes overlapped by variant | 387 |
| calculated: within single gene | 1 |
| submitted: asserted, but not computed | 1 |
| submitted: genes overlapped by variant | 1 |

Exact GeneID lookup in the retained human NCBI reference classified those
relationship entries as 104 protein-coding, 31 ncRNA, 209 biological-region,
15 snRNA, 28 tRNA, two pseudo and one snoRNA. Counts are relationship entries,
not unique entities, and this bounded diagnostic is not an independent review.

Source relationship types must remain explicit. Neither a source-calculated
overlap nor a submitted assertion establishes functional effects, dosage,
clinical significance or a causal target. Symbol-only diagnostic matches in
the probe are not approved mappings. No bridge links or quality credit were added.

Official context: [ClinVar downloads](https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/)
and [ClinVar record properties](https://www.ncbi.nlm.nih.gov/clinvar/docs/properties/).

## Concrete proposed contract change — draft, not implemented

The user selected preparation of the source-aware contract for review.
The detailed [review packet](../data_governance/source_annotation_contract_review.md)
and [machine-readable draft](../../contracts/source_annotation_policy.draft.json)
now specify proposed thresholds, denominators, consumer handling and activation
requirements. This selection does not approve activation or replace the gate.

Retain the existing gate and history until the data/scientific contract is
reviewed. Add a typed, versioned source-relationship table retaining VCV
accession/version, variant identity, GeneID/HGNC identifier, source relationship
type, assembly/location, source hash, retrieval time and entity classification.

Evaluate separate questions explicitly:

1. **Source annotation integrity:** every requested VCV returned exactly once;
   complete recorded list, source-to-run identity and release/assembly agreement;
   all entries accounted for, including non-gene entities and conflicts.
2. **Entity identity:** exact stable identifiers reconcile to pinned authoritative
   references, with missing, retired, contradictory and ambiguous states.
3. **Gene-model applicability:** only supported current gene entities enter
   conventional gene consumers; biological regions remain typed entities.
4. **Biological effect acceptance:** separate independent evidence/reviewer
   decisions; source overlap is never an effect decision.

Acceptance thresholds, denominator treatment and downstream handling must be
specified and reviewed before any replacement gate can unblock the pipeline.
This proposal does not simply remove difficult variants or increase 5%.
The alternative is retaining the current contract and obtaining independent
adjudication sufficient to resolve at least 396 additional variants.

After a contract decision: acquire full bounded XML evidence, validate every
relationship, implement/test the approved representation and migration, assign
a new isolated run identity, then run acquisition → Silver → Gold → Spark →
quality → analytics → training → MLflow → final verification. Preserve failed
history and serving assets; keep scheduling paused if any required stage fails.

## Verification and artifacts

- 56 focused tests passed, including five new VCV parser tests. Missing,
  duplicate, unexpected and composite responses fail explicitly.
- Initial Windows test attempt: 50 passed, six fixture setup errors because
  the sandbox temporary directory was unavailable. Re-running with a new
  workspace `--basetemp` produced the complete 56-test pass.
- Reproducible read-only probe: `scripts/probe_clinvar_gene_lists.py`.
- Local evidence: `.tools/clinvar-xml-gene-review-20261023/` contains raw XML,
  assessment, test XML and retained-output quality recheck with Gold hashes.
- Safe summary: `evidence/clinvar_xml_gene_review_20261023/summary.json`.

The current working source already uses fresh-v9 for pre-existing structural
effect work; no v9 run was started or reused by this investigation. Unrelated
workspace changes are retained.
