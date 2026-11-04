# V2.1 acceptance packet

Prepared: 2026-10-21\
Decision: **open — final acceptance pending**. The user-authorized local
engineering Compose deployment is running; public rollout is not approved.

## Acceptance matrix

| Criterion from release plan | Evidence | Decision |
|---|---|---|
| Evidence-safe navigation | Discover, Data Atlas, Targets, Findings, Literature, Models and Operations; legacy routes preserved | Implemented |
| Shared evidence presentation | EvidenceBadge, ProvenanceDrawer, FreshnessBadge, LimitationPanel, EmptyEvidenceState and ReviewStatus; component tests | Implemented |
| Semantic states include text/icons | Component tests cover observed, literature-supported, predicted, hypothesis, conflicting, missing and blocked | Implemented |
| Fixed values labelled or removed | Overview/Pipeline fixture labels; About stale metrics removed; invented variant fields/radar removed; health verification not inferred | Audited fixes delivered; final reviewer inspection pending |
| Primary-flow automated accessibility | Structural axe checks, keyboard journeys and selected contrast checks recorded in accessibility/result reviews | Scoped checks pass; full rendered AA claim remains unsupported |
| Existing route compatibility | Original routes retained; separately built flag-off image displays legacy Overview/navigation with fixture labels | Isolated feature-flag drill passed |
| Reproducible source reference | 236-file integration checkpoint; 177 non-document files unchanged; 44 packaged API files and 55 runtime package versions match | Scoped baseline review passed; clean release commit pending |
| Application runtime recovery | Preserved API/frontend pair started on isolated network; five serving/inference checks passed against read-only data | Isolated application recovery passed; database/volume restore not tested |
| Independent acceptance | No signed independent decision yet | Pending |

## Evidence index

- `v2_1_foundation_evidence.md`: implementation slices and verification history.
- `v2_1_accessibility_review.md`: route scans, keyboard and mobile evidence.
- `v2_1_results_review.md`: generated ML/XAI, contrast scope and limitations.
- `evidence/v2-accessibility/`: mobile layouts.
- `evidence/v2-results-review/`: read-only contrast scan, observations and result capture.
- `evidence/v2_1_checkpoint_receipt.json`: archive identity and 220-file restore drill.
- `v2_1_compose_acceptance_review.md`: deployed baseline, responsive, contrast,
  feature-flag and isolated runtime-recovery evidence from 2026-10-21.

ReviewStatus now consumes the manifest's promotion_review gate. Unknown or absent
review data displays unavailable. A technical pass is explicitly distinct from
scientific validity and promotion approval.

## Required closure work

1. Run and record a native screen-reader journey: navigation → target query →
   provenance → expression text table → model result and SHAP/LIME controls.
2. Finish rendered contrast for skipped gradients/translucent states and broader
   browser/state coverage. Discover's remaining settled labels/gradient text
   are checked in `release_baseline_review.md`; second-browser execution is
   still unavailable. Existing scoped checks are not AA certification.
3. Independent reviewer records reviewed artifact IDs, findings and decision.
4. Complete the reviewed Git release baseline and broader data/volume recovery
   checks. Feature-flag and application-runtime restoration passed in isolated
   containers; the live V2 release was not switched backward for the drill.

No downstream gate is marked complete while these items remain open. Manual
screen-reader evidence or independent approval must not be inferred from tests.

## Source checkpoint and restoration procedure

Run `python scripts/create_source_checkpoint.py` from the project. It creates a
new exclusive ZIP and per-file SHA-256 manifest under `.tools/checkpoints/` and
verifies every archived entry. It captures uncommitted source without changing
the working tree, Git index or branch. The receipt records the actual filenames.

This is a source checkpoint, not a platform backup. It excludes .env files,
datasets/models under data_lake, MLflow runs, database volumes, Terraform state,
dependencies and Git history. Preserve runtime assets through their own backup
process before deployment. Do not overwrite the current dirty working tree.

For a restore drill: verify the ZIP hash against its manifest, extract into a
new workspace directory, compare every file with its manifest, recreate the
documented dependencies, and run the relevant checks. Supply local environment
and dataset/model assets separately. VITE_V2_UI_ENABLED=false requires rebuilding
the frontend; it does not roll back API changes or source data.

The archive manifest identifies file bytes; it does not prove reproducible
scientific results, runtime readiness or an independent release decision.
