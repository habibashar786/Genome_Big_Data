# Scope reconciliation and local Compose integration

Date: 2026-10-21\
Result: current frontend/API integrated into the existing local engineering stack.
This is not full-scope local acceptance, V2.1 approval or public/cloud release.

## Scope and repository reconciliation

- `scope_requirement_ledger.json` accounts for 25 core requirements, six E-track
  requirements and seven V2 gates (38 total). Historical delivery is distinct
  from current integrated acceptance; no scope was removed.
- `repository_reconciliation.json` records the starting branch/revision and
  modified/untracked files without capturing environment values. Existing work
  was preserved; no bulk staging, reset, clean or commit was performed.
- `research_scope_briefs.md` bounds the first chemistry/assay and generative
  research increments. Publisher/model/schema decisions remain explicit blockers.
- A deliberately reviewed release commit and complete requirement-to-test mapping
  remain outstanding. The inventory is not a claim of a clean release branch.

## Build and runtime changes

- Captured 55 API runtime package versions in `requirements-api.lock.txt` and
  rebuilt against those versions; existing trained-model compatibility verified.
  This is a version lock, not package-hash or OS-image reproducibility proof.
- Updated frontend builder and CI Node selection to 22, consistent with the
  frontend tools' recorded engine requirements; npm uses package-lock.json.
- Excluded virtual environments, local checkpoints/tools, transient test output,
  MLflow runs, Terraform state and datasets from Docker build context. API data
  remains a read-only host mount instead of an image copy.
- Added explicit VITE_V2_UI_ENABLED build argument for the Compose frontend.
- Measured a cold expression query at 4.285 seconds, beyond the former four-second
  client timeout. Increased expression request timeout to 15 seconds; explicit
  pending/error handling remains. Rebuilt and replaced the frontend afterward.

Only api/frontend were replaced using `up --no-deps --no-build --wait`. Nine
dependency containers retained their IDs. All 11 fingerprinted model and lineage
artifacts remained byte-identical. No volume deletion or database migration ran.

## Validation

| Check | Result |
|---|---|
| Compose configuration | Valid |
| Frontend | 34 tests pass, Oxlint clean; production image built |
| API/inventory regressions | 23 tests pass; existing TestClient deprecation warning |
| New API disposable-container check | App imports, 24-feature trained model loads, four datasets found |
| Runtime dependency check | pip check: no broken requirements |
| Frontend-proxy smoke checks | 9/9 pass; see smoke_results.json |
| Platform connectivity | 7/7 services healthy from integrated API |
| Data | Four registered sources/five silver collections; TP53 891 variant matches and 54 tissue records available |
| Model/evidence | Actual inference and SHAP/LIME available; persisted ROC-AUC 0.605156; 15/15 evidence artifacts present; promotion remains blocked |
| Browser | New Data Atlas loads at localhost:3000/data with four live cards |

Evidence directory: `evidence/local_compose_20261021/`. Runtime timings describe
one observed check, not a benchmark or service-level guarantee. Smoke tests
exercise serving/inference, not a fresh ingestion/training run or full pipeline.

## Rollback assets

- Frontend image: `genomeflow-frontend:pre-local-20261021`.
- Original running API image was not taggable; its filesystem was exported to
  `.tools/checkpoints/pre-local-api-20261021-rootfs.tar` and imported as
  `genomeflow-api:pre-local-20261021`. A disposable import check passed.
- `docker/compose.rollback-local.yml` explicitly restores the imported API's
  entrypoint, working directory, user and PATH; it inherits the existing local
  environment and read-only data mount. Configuration validation passed.

From the repository root, if rollback is needed:

```powershell
docker compose -f docker-compose.yml -f docker/compose.rollback-local.yml up -d --no-deps --no-build --wait api frontend
```

Do not remove named volumes. This rollback reference restores application
serving only; it is not a database/data/MLflow backup or a completed live rollback
drill. Recovery assets are local and ignored by Git.

## Next dependency-ready work

Finish L01's reviewed release baseline and detailed traceability, then use this
Compose environment for L03 V2.1 manual accessibility/independent review and
runtime recovery. Continue L04 data contracts and V2.2 target workspaces under
the master dependency plan. Full pipeline/security/soak/capacity acceptance and
the remaining research packages must pass before public-cloud selection.
