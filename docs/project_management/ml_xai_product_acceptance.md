# GenomeFlow ML, XAI & Knowledge Experience — Acceptance Standard

## Purpose

This replaces the earlier feature-complete interpretation of Phases 12–15 with
a product-quality acceptance standard. A capability is accepted only when its
real artifact, API contract, dashboard view, tests, and limitations agree.

## Non-negotiable evidence rule

The dashboard must never display a fixed, invented, or client-calculated value
as if it came from a trained model. Every evaluation metric, prediction,
attribution, model comparison, and knowledge response must identify its source
artifact or clearly state that it is unavailable.

## Delivery sequence

| Increment | Backend evidence | Dashboard outcome | Acceptance test |
|---|---|---|---|
| 1. Evaluation | Out-of-fold predictions, ROC points, confusion matrix, accuracy/precision/recall/F1/AUC, threshold, dataset/run metadata | Evaluation page with ROC and confusion matrix; compare candidate models | Values match the persisted artifact exactly |
| 2. XAI | SHAP global/local artifact and LIME local explanation with method/version/status | Prediction view labels SHAP vs LIME; shows signed contributions and limitations | API response is derived from the submitted row and artifact/model |
| 3. Knowledge assistant | Versioned local knowledge documents, retrieval citations, refusal/guardrail behavior | Ask-about-methods panel with cited source excerpts | Answers cite known repository documents and reject clinical advice |
| 4. Quality gates | Threshold policy, artifact schema validation, reproducibility metadata | Quality status cards and failed-gate explanation | Failed/incomplete runs cannot be presented as promoted |
| 5. Product audit | End-to-end test, screenshot/demo, documentation, no mock production claims | All feature states are visible and auditable | Each visible result has a test and traceable source |

## Quality policy

- The survival task is an exploratory public/synthetic-data classification demo,
  not a diagnostic, treatment, prognostic, or causal system.
- ROC-AUC, accuracy, and feature attributions measure model behavior on the
  recorded split/CV procedure; they do not prove clinical validity.
- SHAP and LIME are complementary approximations. Their agreement is useful
  context, not proof of biological causation.
- The knowledge assistant explains repository methods and artifacts only. It
  must cite sources and refuse patient-specific or clinical interpretation.

## Current baseline and gaps

| Area | Existing evidence | Gap to close |
|---|---|---|
| Evaluation | Persisted out-of-fold predictions, ROC/PR/calibration, threshold, confusion counts, candidate comparison, and a live evidence-only dashboard | Add run provenance, schema validation, reproducibility verification, and promotion gates |
| SHAP | Global SHAP sidecar plus live `shap.TreeExplainer` local values, method/status/implementation labels, and no hidden fallback | Add model/run identifier and explanation-fidelity review |
| LIME | Live deterministic `LimeTabularExplainer` local surrogate over a persisted model-run background, with method/status/seed/limitations | Add perturbation diagnostics and explanation-fidelity review |
| GenAI / knowledge | Local allow-listed repository retrieval with cited excerpts, a visible Knowledge Evidence page, and clinical-advice refusal | Add semantic retrieval quality evaluation, source-version manifest, and expanded non-clinical corpus; never expose chain-of-thought |
| UI | Live evaluation is evidence-backed; Knowledge Evidence shows fingerprinted artifacts, source registry, current data-contract pass/warn/fail results, and explicit gene-resolution diagnostics; Variant Explorer and Expression show live gold-source + silver-lineage metadata and do not silently substitute curated data | Make source provenance, unavailable states, and quality gates consistent across every page |
