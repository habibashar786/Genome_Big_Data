"""
Configuration settings for GenomeFlow Machine Learning Pipeline (Phase 12).
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class MLSettings(BaseSettings):
    """Configuration settings for ML feature engineering, training, and artifact storage."""

    gold_root: Path = Field(default_factory=lambda: PROJECT_ROOT / "data_lake" / "gold")
    analytics_root: Path = Field(default_factory=lambda: PROJECT_ROOT / "data_lake" / "gold" / "analytics")
    model_output_dir: Path = Field(default_factory=lambda: PROJECT_ROOT / "data_lake" / "gold" / "ml_models")

    # Target & modeling parameters
    random_seed: int = 42
    cv_folds: int = 5
    test_size: float = 0.2

    # Top driver genes selected for feature engineering matrix
    driver_gene_panel: list[str] = [
        "TP53", "BRCA1", "BRCA2", "EGFR", "KRAS",
        "PIK3CA", "PTEN", "MYC", "RB1", "BRAF", "ERBB2"
    ]

    # Model choices
    model_type: str = "random_forest"  # "random_forest", "hist_gradient_boosting", or "logistic_regression"
    ml_input_profile: str = "multiomic"
    n_estimators: int = 100
    max_depth: int | None = 6

    # MLOps & Experiment Tracking (Phase 18)
    mlflow_tracking_uri: str = "http://localhost:5000"
    mlflow_experiment_name: str = "genomeflow-survival-prediction"
    mlflow_enabled: bool = True

    # Non-causation disclaimer required by project non-negotiables
    disclaimer: str = (
        "Model predictions reflect statistical correlation within public/synthetic cohort data only. "
        "They MUST NOT be interpreted as clinical diagnosis, prognostic certainty, or biological causation."
    )


ml_settings = MLSettings()
