# V2.1 local Compose baseline and acceptance review

Date: 2026-10-21\
Decision: engineering checks pass within the scope below; V2.1 gate remains open.

## Verified release baseline

- Both running application image IDs match the integration receipt.
- All 177 non-document files in the integration source checkpoint remain unchanged.
- All 44 packaged API/ML/data source files match their workspace bytes.
- All 55 locked runtime package versions match the running API.
- The Git branch is still dirty. A verified source checkpoint is not a reviewed
  clean commit/tag, and no unrelated work was staged, discarded or committed.

## Acceptance checks performed

| Area | Result |
|---|---|
| Deployed UI/layout | Nine routes at requested 390/768/1280 widths: 27 checks, zero document overflow or unlabelled visible form controls; one main landmark per page |
| Rendered contrast | 1,544 English text elements across nine loaded routes, zero calculated failures; solid/translucent backgrounds and gradient-stop bounds included |
| Remaining contrast exclusions | Ten Discover elements with unsupported filtered/animated rendering; calculation is not a pixel-level AA certification |
| Feature-flag fallback | Separately tagged image built with VITE_V2_UI_ENABLED=false; browser shows Overview, legacy navigation and explicit fixture notice; health/variant API calls pass |
| Isolated runtime recovery | Preserved API filesystem image and preserved frontend image started together on a separate network; health, variant retrieval and trained-model inference pass; SHAP/LIME status returned |
| Live-release preservation | Existing V2 image IDs unchanged; seven platform connections healthy; 11 model/lineage hashes unchanged |
| Cleanup | Only the three temporary acceptance containers and their separate network removed; no data volumes removed; image recovery references retained |

The five isolated HTTP checks consist of health and variants in each acceptance
environment plus inference in the restored pair. They do not test a restored
database, freshly ingested dataset, MLflow volume, batch pipeline or full training.

Contrast was measured in Static motion mode to avoid transition-frame artifacts.
The prior Full preference and viewport were restored afterward. The initial
measurements are retained: they included page transitions and a CSS-color test
of the multicolour DNA emoji; these are not final text-contrast findings. The
settled calculation excludes colour emoji, gradients with unsupported rendering,
opacity/filter cases and non-English text. No cross-browser or screen-reader
certification is inferred from the current Chromium browser's accessibility tree.

Artifacts: `evidence/v2_1_compose_acceptance/` contains the baseline comparison,
layout measurements, initial/settled contrast observations, read-only scan code,
recovery checks, summary JSON and screenshots. The localhost:3000 portal remains
on V2. Temporary localhost:3002/3003 acceptance endpoints have been removed.

## Remaining blockers and reviewer handoff

1. Run a native screen-reader journey and record reader/browser versions,
   actual announcements, keyboard focus, defects and outcome. This session's
   browser controls expose DOM/accessibility information but cannot operate a
   native reader or verify spoken output. See `v2_1_manual_acceptance.md`.
2. Resolve or explicitly review the ten filtered Discover elements and test
   representative hover/focus/error/generated-result states in another browser.
3. A named independent reviewer must inspect the artifacts and record a decision.
   The agent's implementation checks are not independent approval.
4. Review/commit the intended release source and complete broader runtime-data
   backup/recovery tests before full-project local acceptance/public release.

No app source changed during this review. The deployed candidate and its
existing frontend/API test results remain the baseline; full-system acceptance
and research-model promotion are separate decisions.
