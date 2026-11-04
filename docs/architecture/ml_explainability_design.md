# GenomeFlow — Phase 13: ML Explainability & Model Interpretability Design

## Overview
Phase 13 introduces model interpretability and explainability into the GenomeFlow platform using **SHAP (SHapley Additive exPlanations)**.

While Phase 12 trained supervised classification models (Random Forest) for genomic survival status prediction, Phase 13 provides mathematical feature attribution to explain **why** the model predicts a specific risk profile for individual patient samples and across the cohort.

---

## Non-Negotiable Framing Rule
> **IMPORTANT:** In strict accordance with Phase 0 rules, all SHAP feature attributions represent **statistical feature contribution within public/synthetic cohorts**, NOT biological causation or clinical diagnostic advice. SHAP outputs and metadata sidecars explicitly state this limitation.

---

## Explainability Architecture

```mermaid
flowchart TD
    subgraph Trained Model Artifacts
        M1[survival_classifier.joblib]
        M2[_model_metadata.json]
    end

    subgraph Feature Matrix (X)
        F1[Demographics: age_at_diagnosis]
        F2[Mutation Burden & Flags: mut_TP53, mut_BRCA1, etc.]
        F3[Expression Signatures: expr_TP53, expr_BRCA1, etc.]
    end

    subgraph SHAP Engine (ml/explainability.py)
        TE[shap.TreeExplainer]
        SV[Compute SHAP Matrix: n_samples x n_features]
    end

    subgraph Artifact Outputs (data_lake/gold/ml_models/)
        A1[shap_summary.json Sidecar]
        A2[Global Feature Ranking]
        A3[Sample-Level Attribution Profiles]
    end

    M1 & M2 & F1 & F2 & F3 --> TE
    TE --> SV
    SV --> A1 & A2 & A3
```

---

## Feature Attribution Methodology

### 1. Global Feature Attribution
Calculates the mean absolute SHAP value for each feature across all subjects in the cohort:

$$\text{Global Attribution}_j = \frac{1}{N} \sum_{i=1}^{N} |\phi_{i, j}|$$

Where $\phi_{i, j}$ is the SHAP value of feature $j$ for subject sample $i$. Higher values indicate stronger global predictive influence.

### 2. Local Sample-Level Attribution
Computes top positive ($\phi_{i, j} > 0$) and negative ($\phi_{i, j} < 0$) feature contributions for individual subjects to explain patient-specific risk scores.

---

## Artifact Schema (`shap_summary.json`)

```json
{
  "explainability_method": "SHAP (SHapley Additive exPlanations)",
  "evaluated_at_utc": "2026-09-25T17:24:00.000000+00:00",
  "n_samples": 100,
  "n_features": 24,
  "global_feature_attributions": {
    "age_at_diagnosis": 0.1425,
    "mutation_count": 0.0982,
    "mut_TP53": 0.0814,
    "expr_BRCA1": 0.0621
  },
  "sample_explanations": [
    {
      "sample_index": 0,
      "top_contributing_features": [
        {"feature": "age_at_diagnosis", "shap_val": 0.1842},
        {"feature": "mut_TP53", "shap_val": 0.1105},
        {"feature": "expr_EGFR", "shap_val": -0.0512}
      ]
    }
  ],
  "disclaimer": "Model predictions reflect statistical correlation within public/synthetic cohort data only. They MUST NOT be interpreted as clinical diagnosis, prognostic certainty, or biological causation."
}
```
