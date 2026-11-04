# Biological source retry and expansion review — 2026-11-04

The loopback research-review preview now serves a verified 501-variant snapshot. Scientific approval and runtime activation remain pending. This is bounded research coverage, not enrichment of all 49,981 retained variants or acceptance of biological effects.

| Measure | Prior snapshot | Current snapshot |
| --- | ---: | ---: |
| Retained variants | 301 | 501 |
| Variants with population observations | 128 | 172 |
| Population observations | 1,697 | 2,303 |
| Variants with pathway memberships | 283 | 456 |
| Pathway memberships | 1,627 | 2,942 |
| Variants with source failures | 73 | 193 |

Fourteen previously affected variants recovered at least one source lookup; thirteen fully recovered. All prior successful observations were preserved. The larger failure count includes the expanded coverage and must not be read as a recovery rate. Failed lookups, source missingness, identity discrepancies, unqueried variants, unspecified population releases and missing denominators remain explicit. Population differences are not classified as biological contradictions.

The capture reused 405 hash-verified source URLs and completed 440 fresh/retry URLs, of which 240 remained unavailable. Retries are bounded; permanent errors and long provider retry windows remain unavailable. Ensembl release 116 and Reactome release 98 match the baseline. Original retrieval timestamps and raw response hashes remain attached to reused observations. Two hundred new positions were selected using a centered systematic grid; this is not a claim of statistical representativeness.

## Verification and preview

The separate 5186/8096 candidate was verified before the 5184/8094 preview switch. Newly covered ClinVar 1847 displays five exact-allele observations and an explicit Reactome 404 gap. Recovered ClinVar 6424 displays eight observations, pathway memberships and its recovered Ensembl state. Browser keyboard submission, disclosure opening and Space selection of population/pathway evidence succeeded; canonical URLs follow submitted IDs. Pre-switch and post-switch browser receipts and screenshots are retained.

API checks passed for graph/variant-table parity, source hash validation, incorrect-pin rejection, supplement disable preserving the base graph and exact graph restoration. All 2,303 frequency observations reproduced from raw responses. All 24 original source, serving and policy pins remain unchanged. Fifty focused backend tests passed during this change. No new JSON-download or native screen-reader acceptance is claimed in this iteration; prior browser/download evidence remains separate.

Preview: http://127.0.0.1:5184/evidence-graph?variation_id=6424

Current immutable snapshot: `.tools/biological-evidence-expanded-20261104`, manifest SHA-256 `6ab74178181a05afc2ec02d7fd5696fb0ade3c4c579720c031d8b7f30e117b58`.

Rollback snapshot: `.tools/biological-evidence-expanded-20261102-v2`, manifest SHA-256 `e2686298b9d84d095b15c903006deb680638e7d07d21bfeea2ed167e7c36d312`. Restart only the local review API with that directory and pin to restore the 301-variant supplement; retained Gold and context inputs are unchanged.

Evidence: `evidence/source_retry_comparison_20261104/` and `evidence/source_retry_validation_20261104/`. Capture and per-attempt outcomes: `.tools/biological-evidence-expanded-20261104/attempts.json`.

## Separate acceptance gates

- Engineering evidence: local API integration, rollback and browser graph verification passed for this candidate.
- Source completeness: open; 193 variants retain one or more source failures, and coverage is bounded to 501 variants.
- Independent scientific review: pending; no independent reviewer assigned. Chronology, biological effects and population comparability remain unapproved.
- Existing gene reconciliation policy: unchanged and still blocked at 2,894/49,981 (5.7902%), above the 5% limit.
- Runtime activation: pending and false. No production activation, model, schedule, policy threshold or retained dataset was changed.
