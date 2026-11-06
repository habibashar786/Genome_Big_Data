# Model-evaluation workflow review — 2026-11-06

Continued Docker testing found a shared-link identity issue in model evaluation: `/evaluation?model=unknown-model` silently selected the active model. Because model artifacts are intentionally unconfigured in this deployment, the page showed only a generic unavailable-artifact message. With artifacts configured, that fallback could show evidence for a different model than the requested ID.

The page now validates model IDs against `active` and `local_multiomic`. Unsupported IDs produce an explicit error and recovery links; no alternate model is requested. Valid model IDs and labels are displayed. Refresh is disabled while loading or for an invalid selection. Unavailable-artifact instructions retain the separate review/activation boundaries rather than directing the user to run a pipeline during paused review.

Two regressions cover unsupported model selection without an active-model request, and the requested local model through pending, failure and successful refresh states. The full frontend suite passes **74 tests across 17 files**. Existing supporting-route accessibility tests passed. The frontend was rebuilt and deployed; no API/model configuration or data was changed.

Real-browser Docker checks verified the unknown-model error and disabled refresh, keyboard navigation to the explicit local model, the displayed `local_multiomic` identity, and same-model refresh. That model remains unavailable (HTTP 503); no metrics or substitute artifact were displayed. This verifies selection/error handling, not model validity, available-model inference or approval.

All seven monitored services remain healthy. All 15 DAGs remain paused and scheduler/DAG processor containers remain stopped. All 24 retained source, serving and policy pins remain unchanged. Scientific approval, runtime activation and model promotion remain pending/false. Existing missing RSEM/model artifacts, unresolved gene/source evidence, accessibility acceptance, ref lint warnings and planned integrations remain open.

Evidence: `evidence/model_selection_20261106/`. These new changes remain local after checkpoint `593361c`; no additional GitHub push was requested in this iteration. Main project: http://127.0.0.1:3000/results.
