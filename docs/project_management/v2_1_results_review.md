# V2.1 rendered contrast and generated-result review

Date: 2026-10-20\
Status: local checks passed within the scope below; gate remains open

## Delivered

- Replaced the browser-calculated Risk Radar and unsupported cohort-percentile
  language with an inspectable snapshot of the submitted research inputs.
- Removed arbitrary High/Moderate/Low Risk bands. The gauge now identifies an
  exploratory model probability for the DECEASED dataset label.
- Invalid/missing model probabilities produce an error, never a substitute score.
- Added prediction loading/completion/error announcements, pressed-state labels
  for gene selections and explanation controls, and wrapping result controls.
- Input edits do not rewrite the submitted-input snapshot for an existing result.
- Removed always-live/port-specific claims from the model-service indicator.
- Restored visible button keyboard focus. Restricted button transitions to
  shadow/border so foreground/background changes cannot pass through unreadable
  intermediate colors.

## Evidence

| Check | Observed result |
|---|---|
| Frontend suite | 33/33 tests pass; result/XAI structural axe, keyboard control, snapshot and invalid-probability cases included |
| Lint/build | Oxlint clean; production build passes |
| Atlas rendered contrast | 87 text elements checked, zero failures, minimum 6.18:1; eight elements skipped |
| Prediction form contrast | 41 checked, zero failures, minimum 6.69:1; one skipped |
| Prediction result contrast | 62 checked, zero failures, minimum 5.58:1; one skipped |
| Settled SHAP contrast | 66 checked, zero failures, minimum 6.38:1; one skipped |
| Settled LIME contrast | 67 checked, zero failures, minimum 6.38:1; one skipped |
| Live demo inference | Response received in 4772ms; submitted inputs and SHAP/LIME views inspected |
| Mobile generated result | viewport 390, document width 384; controls wrap and submitted values remain readable |
| Tablet generated result | requested viewport 768; observed innerWidth 769, document width 763; no horizontal document overflow |

Artifacts: `evidence/v2-results-review/contrast-scan.js`,
`contrast-observations.json` and `prediction-mobile.png`.

The observations intentionally retain a pre-fix transition scan with two
low-contrast buttons, followed by settled passing scans. This finding led to the
button-transition fix; it is not represented as an all-pass original audit.

## Limits and remaining gates

The read-only DOM contrast calculation composites solid/transparent backgrounds
and applies 4.5:1 normal/3:1 large-text thresholds. It skips gradients, opacity,
unsupported backgrounds and does not certify rendered pixels, focus overlays,
all chart content or every route/state. Viewport overrides were reset.

jsdom axe result tests exclude contrast; tests label model responses as fixtures.
The browser verification separately used the live local research model. Neither
the test fixture nor the live probability is evidence of clinical validity.

Native screen-reader testing and broader rendered contrast/cross-browser checks
remain unperformed. Named independent review and a reproducible repository/
rollback checkpoint remain required before gate closure and Docker rollout.
No cloud deployment or model promotion is implied.

Rollback: restore prior frontend sources/build. This change modifies no API,
training data, persisted model or evaluation artifact.
