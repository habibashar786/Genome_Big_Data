# GenomeFlow — Phase 12: Machine Learning Pipeline Design

## Overview
Phase 12 introduces a machine learning layer built on top of the Gold star schema (`fact_expression`, `fact_mutation`, `dim_subject`) and Phase 11 analytics views (`gene_cross_fact_rollup`, `survival_by_mutation`).

The primary task is **Genomic Survival Outcome Prediction**: predicting subject vital status (`DECEASED` vs `LIVING`) from multi-omic patient profiles (gene expression signatures, somatic driver mutations, total mutation burden, and age).

---

## Non-Negotiable Framing Rule
> **IMPORTANT:** In strict accordance with Phase 0 rules, all ML predictions represent **statistical correlation within public/synthetic cohorts**, NOT biological causation or clinical diagnostic advice. Model outputs, evaluation logs, and model metadata sidecars explicitly state this limitation.

---

## Pipeline Architecture

```mermaid
flowchart TD
    subgraph Data Lake & Analytics
        G1[dim_subject]
        G2[fact_mutation]
        G3[fact_expression]
        A1[survival_by_mutation]
    end

    subgraph Feature Engineering (ml/feature_engineering.py)
        FE1[Impute & Standardize Demographics - Age]
        FE2[Somatic Mutation Burden & Driver Flags]
        FE3[Gene Expression Profile Matrix - TPM]
        FE4[Merge Feature Matrix X & Target y]
    end

    subgraph Model Training & CV (ml/model_trainer.py)
        CV[5-Fold Stratified Cross Validation]
        RF[RandomForest / HistGradientBoosting Pipeline]
        M1[Mean ROC-AUC & F1 Evaluation]
    end

    subgraph Model Artifacts (data_lake/gold/ml_models/)
        P1[survival_classifier.joblib]
        P2[_model_metadata.json Sidecar]
    end

    G1 --> FE1
    G2 --> FE2
    G3 --> FE3
    A1 --> FE4
    FE1 & FE2 & FE3 & FE4 --> CV
    CV --> RF
    RF --> M1
    M1 --> P1 & P2
```

---

## Feature Matrix Representation ($X$)

Features are constructed per subject (`subject_key`):

| Feature Name | Type | Description | Source |
| :--- | :--- | :--- | :--- |
| `age_at_diagnosis` | Continuous | Subject age (imputed with median if missing) | `dim_subject` |
| `mutation_count` | Integer | Total somatic mutation count across panel | `fact_mutation` |
| `mut_<GENE>` | Binary (0/1) | Somatic driver gene mutation presence (`TP53`, `BRCA1`, `BRCA2`, `EGFR`, `KRAS`, `PIK3CA`, `PTEN`, `MYC`, `RB1`, `BRAF`, `ERBB2`) | `fact_mutation` |
| `expr_<GENE>` | Continuous (TPM) | Median gene expression level for driver panel | `fact_expression` |

---

## Target Definition ($y$)

- **Binary Label:** `target_deceased` (1 = Deceased, 0 = Living) derived from `dim_subject.os_status`.

---

## Cross-Validation & Model Evaluation

- **Stratification:** 5-Fold Stratified K-Fold CV to preserve class ratio across splits.
- **Metrics Tracked:** ROC-AUC, F1 Score, Precision, Recall, Accuracy, Confusion Matrix.
- **Model Pipeline:** `StandardScaler` + `RandomForestClassifier(class_weight="balanced")` or `HistGradientBoostingClassifier`.

---

## Artifact Sidecar Schema (`_model_metadata.json`)

```json
{
  "model_name": "GenomeFlow Survival Outcome Classifier",
  "model_type": "random_forest",
  "trained_at_utc": "2026-09-25T16:51:26.000000+00:00",
  "n_samples": 100,
  "n_features": 24,
  "metrics": {
    "mean_roc_auc": 0.8125,
    "mean_f1": 0.7420,
    "mean_accuracy": 0.7800
  },
  "disclaimer": "Model predictions reflect statistical correlation within public/synthetic cohort data only. They MUST NOT be interpreted as clinical diagnosis, prognostic certainty, or biological causation."
}
```
