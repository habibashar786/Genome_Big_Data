# Research review engineering candidate — 1 November 2026

The user authorized the research review milestone, visible unresolved records and separate acceptance gates. No independent reviewer is available. Engineering preparation may proceed; scientific approval remains pending.

## Delivered

- Authorization record: `research_review_authorization_20261101.json`.
- Separate proposed contract: `../../contracts/source_annotation_review_candidate.json`. It remains ineffective and does not supersede the active reconciliation policy or edit the sealed scientific decision packet.
- The context API exposes separate consumer/scientific acceptance states and full-variant identity counts independent of pagination. The UI explicitly labels review as an engineering candidate, scientific review as pending, and identity/new analytical/model use as unapproved.
- Accounting validation rejects unknown identity states and missing/invalid gene-coverage states.
- The candidate runner requires a new output directory and no longer writes frontend serving artifacts. Its evidence pins the bridge, gene dimension, candidate contract and user authorization alongside the other inputs.

## Full retained-population rehearsal

49,981 variants and 508,451 relationships pass implemented source accounting. This is accounting readiness, not complete source/reference chronology or scientific acceptance. The isolated technical identity candidate retains 803 unresolved entries across 686 variants in `quarantined_relationships.csv`. The 507,648 technically identified entries are not scientifically approved identities. There are 111 explicitly source-empty variants.

The unchanged legacy gene gate fails: 2,894/49,981 unresolved (5.790200%). Release alignment and structural effects remain pending. Overall release remains blocked. No new download, model training, live migration, schedule activation or public deployment was performed.

## Verification

23 focused Python tests and 12 context UI tests pass. The frontend production build passes. Lint exits successfully with existing pagination ref warnings. The sandbox API test attempt hung in Windows asyncio socketpair creation; the approved outside-sandbox run passed. Verification and hashes are retained in `evidence/research_review_20261101/verification.json`.

Reproduce from the repository root, using a new output directory each time:

```powershell
.venv-win/Scripts/python.exe -m scripts.run_assessment_candidate --output docs/project_management/evidence/research_review_NEW
.venv-win/Scripts/python.exe -m pytest tests/test_assessment_candidate.py tests/test_context_api.py -q
```

Frontend checks from `frontend`: `npm test -- src/v2/ContextReview.test.jsx`, `npm run build`, `npm run lint`.

## Remaining acceptance work

Obtain named independent decisions on entity/relationship allowlists, identity exceptions, release/locus equivalence, consumer populations and successor-gate scope. Review and bind any signed decision to the revised contract and full-population evidence. Consumer migration, rollback and integrated release acceptance remain required before activation. Continue unrelated dependency-ready engineering under the existing local-first plan; this candidate does not close the broader platform milestone.
