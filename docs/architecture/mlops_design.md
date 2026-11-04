# GenomeFlow — Phase 18: MLOps, Experiment Tracking & Model Governance Design

## Overview
Phase 18 integrates enterprise-grade **MLOps, Experiment Tracking, and Model Governance** into the GenomeFlow platform using **MLflow**.

Building on the machine learning pipelines (Phase 12) and SHAP explainability sidecars (Phase 13), Phase 18 provides automated tracking of hyperparameters, cross-validation metrics, feature importances, model serialization artifacts, and explainability sidecars. It also establishes containerized orchestration for the MLflow tracking server within `docker-compose.yml`.

---

## Non-Negotiable Framing Rule
> **IMPORTANT:** In strict compliance with Phase 0 foundational constraints, all tracked models, cross-validation metrics, and feature importances reflect **statistical patterns within public and synthetic cohorts**. They are intended exclusively for research and big data benchmarking, NEVER for clinical diagnostics, patient triage, or healthcare treatment decisions.

---

## MLOps Architecture

```mermaid
flowchart TD
    subgraph Data & Pipeline Layer
        X[Genomic Feature Matrix]
        y[Binary Survival Target]
        FE[Feature Engineering Engine]
    end

    subgraph Training & Validation Layer (ml/model_trainer.py)
        CV[Stratified K-Fold Cross Validation]
        PIPE[Scikit-learn Pipeline\nStandardScaler + RandomForest]
        SHAP[SHAP TreeExplainer]
    end

    subgraph MLOps & Experiment Tracking (mlflow)
        RUN[MLflow Run Context]
        PARAMS[Hyperparameters:\nn_estimators, max_depth, cv_folds]
        METRICS[Metrics:\nmean_roc_auc, mean_f1, feat_imp_*]
        TAGS[Tags:\nplatform=GenomeFlow, reference_genome=GRCh38]
        ARTS[Artifacts:\nskops-serialized Model, _model_metadata.json, shap_summary.json]
    end

    subgraph Serving & Storage Infrastructure
        TS[MLflow Tracking Server\nPort 5000]
        PG[(PostgreSQL Metadata Backend)]
        VOL[(Artifact Volume Store / Local File Store)]
        FASTAPI[FastAPI Model Serving API]
    end

    X & y --> FE --> CV & PIPE
    PIPE --> SHAP
    PIPE & CV & SHAP --> RUN
    RUN --> PARAMS & METRICS & TAGS & ARTS
    PARAMS & METRICS & TAGS --> TS --> PG
    ARTS --> TS --> VOL
    VOL --> FASTAPI
```

---

## Core Components & Capabilities

### 1. Unified Run Logging (`ml/model_trainer.py:log_mlflow_run`)
Every execution of `ml/run_pipeline.py` or automated retraining logs an experiment run containing:
- **Parameters**: `model_type`, `n_samples`, `n_features`, `cv_folds`, `random_seed`, plus estimator-specific hyperparameters (`n_estimators`, `max_depth`).
- **Cross-Validation Metrics**: `mean_roc_auc`, `mean_f1`, `mean_precision`, `mean_recall`, standard deviations across folds.
- **Feature Importance Metrics**: Individual importance scores for top driver features (`feat_imp_mut_TP53`, `feat_imp_age_at_diagnosis`, etc.) recorded as scalar metrics for easy comparative visualization across runs.
- **Tags**: Environment metadata including `platform: GenomeFlow`, `reference_genome: GRCh38`, and timestamp.
- **Model Artifact**: Serialized Scikit-learn Pipeline with explicit `skops_trusted_types` security configuration for tree-based structures.
- **Sidecar Artifacts**: Standardized JSON sidecars including `_model_metadata.json` and `shap_summary.json` linked directly to the run.

### 2. Configuration Schema (`ml/config.py:MLSettings`)
MLOps behavior is configured dynamically through environment variables:
| Variable | Default Value | Description |
|----------|---------------|-------------|
| `MLFLOW_TRACKING_URI` | `http://localhost:5000` | Target MLflow tracking server URI or SQLite URI |
| `MLFLOW_EXPERIMENT_NAME` | `genomeflow-survival-prediction` | Active experiment bucket name |
| `MLFLOW_ENABLED` | `true` | Boolean toggle allowing pipelines to bypass remote tracking |

### 3. Graceful Fallback & Offline Resilience
Production pipelines must not fail if an external monitoring server is temporarily unavailable. If the MLflow server is offline, times out, or is unreachable:
1. `log_mlflow_run` catches connection exceptions and logs a descriptive warning.
2. Local training completes without interruption.
3. Model artifacts and metadata sidecars are safely written to disk (`data_lake/gold/ml_models/`).
4. Pipeline returns the trained model and exits with code 0.

### 4. Containerized Infrastructure (`docker-compose.yml`)
The platform includes an MLflow tracking server service configured for seamless local and cloud orchestration:
- **Service Name**: `mlflow`
- **Port**: `5000:5000`
- **Backend Store**: PostgreSQL (`postgresql://genomeflow:genomeflow_secure_password_2026@postgres:5432/genomeflow_db`)
- **Default Artifact Root**: `/mlflow/artifacts` persisted via Docker volume `mlflow_data`
- **Health Checks & Startup Ordering**: Waits for `postgres` service healthy before launching.

---

## Verification & Validation Suite
Automated validation is maintained in `tests/test_mlops.py`:
- `test_mlops_config_attributes`: Verifies configuration schema, defaults, and type correctness.
- `test_mlops_logging_local_tracking_uri`: End-to-end integration test creating a local SQLite tracking database, running cross-validation, logging parameters, metrics, tags, sidecars, and verifying model loadability (`mlflow.sklearn.load_model`).
- `test_mlops_graceful_fallback_unreachable_server`: Confirms offline tolerance by asserting that an unreachable server URL fails gracefully without raising unhandled exceptions.
