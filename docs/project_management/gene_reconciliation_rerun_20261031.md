# Gene reconciliation rebuild and quality rerun — 2026-10-31

The user requested work on the gene reconciliation blocker and a quality rerun.
Current code rebuilt Gold from the retained fresh-v8 Silver data and pinned HGNC,
NCBI and Ensembl archive references into a separate local directory. **The quality
gate still fails at 2,895/49,981 variants (5.792201%) versus 5%.** No additional
gene assignments were justified by this replay. This is a retained-input rebuild,
not a new source download, Airflow run or successful full pipeline acceptance.

## Verified results

| Item | Result |
|---|---:|
| Complete variants | 47,086 |
| Unresolved variants | 2,895 |
| Descriptive/missing annotation variants | 2,431 |
| Non-gene entity applicability variants | 448 |
| Identifier/target unestablished variants | 11 |
| Identifier/chromosome conflict variants | 5 |
| Full implemented quality checks | 11 pass, 1 warning, 1 failure |
| Reconciliation/NCBI/structural/applicability tests | 68 pass |
| Ruff for new replay helper | Pass |
| Retained Silver, Gold and reference file hashes after replay | Unchanged |

The warning concerns unresolved GTEx identifiers (2.82%). The failure is ClinVar
complete gene-link coverage. The current structural geometry/effect review tables
were also rebuilt and their implemented integrity check passed; this does not
approve biological effects. The earlier failed runs and their quality reports
were preserved.

At most 2,499 unresolved variants are permitted by the unchanged 5% threshold,
so at least **396 additional complete variants** are needed. Even the hypothetical
resolution of all 16 identifier/conflict cases leaves 2,879 unresolved (5.760189%).
Thus identifier cleanup alone cannot clear this blocker. Those 16 cases are a
triage bucket, not 16 established safe fixes: pinned NCBI records include missing
explicit Ensembl cross-references and conflicts that cannot be guessed away.

## Delivered tooling and evidence

Added `scripts/rerun_reconciliation_quality.py` to rebuild using the existing Gold
builder and run every implemented quality check without Docker. It requires a new,
separate output directory, disables database writes, verifies reference hashes
through the existing loaders and hashes retained inputs before/after execution.
It exports every pending token with VariationID and a disjoint variant review
bucket, plus full quality results, source-code hashes and input hashes. A failed
quality result deliberately returns exit code 1.

```powershell
.venv-win/Scripts/python.exe -m scripts.rerun_reconciliation_quality --data-lake .tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake --output .tools/reconciliation-rerun-20261031
.venv-win/Scripts/python.exe -m pytest tests/test_gene_reconciliation.py tests/test_ncbi_reconciliation.py tests/test_structural_reconciliation.py tests/test_annotation_applicability.py -q --junitxml=.tools/reconciliation-20261031-tests.xml
```

Use a new output path for another replay; existing results cannot be overwritten.
Raw rebuilt tables and the complete token queue are in
`.tools/reconciliation-rerun-20261031/`. Reviewable copies of the summary,
quality report and test receipt are in
`evidence/gene_reconciliation_20261031/`.

## Remaining decision and implementation dependency

The retained XML investigation already distinguishes source relationships from
gene identity and biological applicability. Its SCI-01–SCI-06 decision records
are still unsigned. The concrete next step is independent adjudication of the
descriptive/non-gene populations and permitted source relationships against the
pinned packet, followed by implementation of approved consumer/gate rules and a
full-population rerun alongside this legacy metric. See
[scientific handoff](scientific_review_handoff_20261024.md).

No overlap candidates, descriptive counts or non-gene records were promoted to
gene assertions to obtain a passing percentage. Thresholds and denominators were
unchanged. Docker was unavailable during this run; the isolated replay did not
start Docker, access scheduler state, resume schedules, publish serving artifacts,
train models or supply independent scientific approval. No current runtime-health
or scheduler-state verification is claimed.
