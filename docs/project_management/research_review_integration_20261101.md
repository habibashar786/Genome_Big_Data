# Research review API/UI/export integration — 1 November 2026

Engineering candidate integration passed. Scientific approval and runtime activation remain pending. No model, schedule, live configuration, active contract or serving data was changed.

## Implemented behavior

`GET /api/v1/evidence/variant-context/{VariationID}/export` downloads a complete single-variant JSON record, using the review API's hash, scope, identity and effect validation. It includes all relationships in source order, full-variant identity counts, pending acceptance states, source/candidate provenance hashes, explicit `scientific_approval=false` and `runtime_activation=false`. Responses use attachment disposition and no-store caching. Failures produce an error rather than a substitute download.

The review UI now offers **Download complete review JSON**, independent of the displayed page. It shows source capture and all-relationship identity counts. The client rejects incomplete exports, unexpected activation states and snapshot changes between inspection and download.

## Rehearsal and results

A separate staged snapshot was assembled from hash-verified retained XML tables plus the exact-key identity candidate. All raw evidence fields were preserved. The staging dataset has 49,981 variants and 508,451 relationships; 507,648 entries are technically identified, 556 conflicting and 247 missing. Technical identification remains distinct from scientific acceptance.

Five representative records were exercised through the full FastAPI application and middleware using in-process HTTP: haplotype 39353, IncludedRecord 15592, source-empty/multi-locus 2374, conflicting-identity 6978 and paginated 3572. For each, every API page matched the complete exported relationships, provenance and identity counts. The 137 relationships for 3572 were exported without pagination loss. The UI tests consume these exact API payloads and compare the downloaded JSON content with the API export.

Rollback checks disabled the review configuration and verified 503 errors without relationship data or download disposition. A wrong manifest hash was rejected even after a prior successful warm-cache read. Restoring the correct settings and clearing the cache reproduced the original complete JSON payload. Original process settings were restored in a finally block. Retained source and serving Parquet pins plus the active policy hash were unchanged.

26 focused backend tests and 24 frontend tests pass. The production frontend build passes. Lint exits 0 with existing pagination ref warnings; backend tests retain the Starlette/httpx deprecation warning. A UI encoding error introduced during editing was corrected before the final passing build. Windows API tests ran with approved outside-sandbox loopback support.

## Evidence and reproduction

Final evidence: `evidence/research_review_integration_20261101_final/` contains `report.json`, `verification.json`, individual complete exports and `api_cases.json`. The earlier non-final run is retained as history. Large staged Parquet files stay under `.tools/research-review-integration-20261101-final/`.

From the repository root, use fresh output paths:

```powershell
.venv-win/Scripts/python.exe -m scripts.integrate_research_review --stage .tools/research-review-NEW --output docs/project_management/evidence/research_review_NEW
.venv-win/Scripts/python.exe -m pytest tests/test_assessment_candidate.py tests/test_context_api.py -q
```

From `frontend`:

```powershell
npm test -- src/v2/ContextReview.test.jsx src/v2/ResearchReview.integration.test.jsx src/pages/Results.test.jsx
npm run build
npm run lint
```

The component integration test imports the retained final API-case artifact; new rehearsal artifacts can be compared against that baseline. Verification hashes bind the tested code and generated payloads.

## Limits and remaining gates

This is full-population staging with representative HTTP and jsdom UI/download verification. It is not an all-variant API sweep, real-browser/native accessibility acceptance, database migration/rollback or live deployment rehearsal. The unchanged legacy gene-completeness gate still fails at 2,894/49,981 (5.790200%); independent entity, relationship, release-alignment and consumer decisions remain pending. Runtime activation and scientific approval are not granted by these passing engineering checks.
