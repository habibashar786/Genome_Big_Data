"""
GenomeFlow ML Feature Engineering Module — Phase 12.

Extracts multi-omic features (gene expression signatures, somatic driver mutations,
demographics) from the Gold star schema / Analytics views to produce subject-level
feature matrix X and binary survival outcome vector y.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from ml.config import ml_settings

logger = logging.getLogger(__name__)


def load_gold_tables(
    gold_dir: Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Loads relevant gold star schema tables (dim_subject, fact_mutation, fact_expression).
    """
    target_gold_dir = gold_dir or ml_settings.gold_root

    def table_path(name: str) -> Path:
        parquet = target_gold_dir / f"{name}.parquet"
        return parquet if parquet.exists() else target_gold_dir / name

    subject_path = table_path("dim_subject")
    mutation_path = table_path("fact_subject_mutation")
    if not mutation_path.exists():
        mutation_path = table_path("fact_mutation")
    expression_path = table_path("fact_subject_expression")
    if not expression_path.exists():
        expression_path = table_path("fact_expression")

    df_subject = pd.DataFrame()
    df_mutation = pd.DataFrame()
    df_expression = pd.DataFrame()

    if subject_path.exists():
        df_subject = pd.read_parquet(subject_path)
    if mutation_path.exists():
        df_mutation = pd.read_parquet(mutation_path)
        if "gene_key" in df_mutation and not {"hgnc_symbol", "gene_symbol"}.intersection(df_mutation.columns):
            gene_path = table_path("dim_gene")
            if not gene_path.exists():
                raise ValueError("Gold mutation gene keys require dim_gene for subject-level features.")
            lookup = pd.read_parquet(gene_path)[["gene_key", "gene_symbol"]]
            df_mutation = df_mutation.merge(lookup, on="gene_key", how="left", validate="many_to_one")
    if expression_path.exists():
        df_expression = pd.read_parquet(expression_path)

    return df_subject, df_mutation, df_expression


def create_feature_matrix(
    df_subject: pd.DataFrame,
    df_mutation: pd.DataFrame,
    df_expression: pd.DataFrame,
    driver_genes: list[str] | None = None,
    input_profile: str = "multiomic",
) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    """
    Constructs subject-level feature matrix X and target label y.
    """
    genes = driver_genes or ml_settings.driver_gene_panel
    if input_profile not in {"multiomic", "clinical_mutation"}:
        raise ValueError(f"Unsupported ML input profile: {input_profile}")

    if df_subject.empty:
        raise ValueError("df_subject is empty. Cannot construct ML dataset without subjects.")

    df = df_subject.copy()
    subj_col = "subject_key" if "subject_key" in df.columns else "subject_id"
    if subj_col not in df or df[subj_col].isna().any() or df[subj_col].duplicated().any():
        raise ValueError("ML subjects require unique non-null subject identity.")
    df["subj_id"] = df[subj_col]

    # Filter/encode survival status
    if "os_status" not in df.columns:
        raise ValueError("Observed os_status is required; outcomes cannot be synthesized.")

    labels = df["os_status"].astype("string").str.strip().str.upper().map(
        {"0:LIVING": 0, "1:DECEASED": 1, "LIVING": 0, "DECEASED": 1})
    excluded_outcomes = int(labels.isna().sum())
    df = df.loc[labels.notna()].copy()
    df["target_deceased"] = labels.loc[labels.notna()].astype(int)
    if df.empty or df["target_deceased"].nunique() < 2:
        raise ValueError("ML requires observed outcomes in both classes.")

    # Demographic features: age_at_diagnosis
    if "age_at_diagnosis" not in df.columns:
        if "age" not in df:
            raise ValueError("Observed age or age_at_diagnosis is required.")
        df["age_at_diagnosis"] = df["age"]
    df["age_at_diagnosis"] = pd.to_numeric(df["age_at_diagnosis"], errors="coerce")
    if df["age_at_diagnosis"].notna().sum() == 0:
        raise ValueError("No observed ages available for ML.")

    # Somatic mutation features per subject
    unique_subjs = df["subj_id"].unique()
    mut_features = pd.DataFrame({"subj_id": unique_subjs})
    mut_features["mutation_count"] = 0

    if not df_mutation.empty:
        m_subj_col = "subject_key" if "subject_key" in df_mutation.columns else ("subject_id" if "subject_id" in df_mutation.columns else None)
        if m_subj_col and m_subj_col in df_mutation.columns:
            df_m = df_mutation.copy()
            if not {"hgnc_symbol", "gene_symbol"}.intersection(df_m.columns):
                raise ValueError("Mutation genes must be resolved before feature construction.")
            df_m["subj_id"] = df_m[m_subj_col]

            # Total mutation count per subject
            counts = df_m.groupby("subj_id").size().reset_index(name="mutation_count")
            mut_features = mut_features.drop(columns=["mutation_count"]).merge(
                counts, on="subj_id", how="left"
            ).fillna({"mutation_count": 0})

            # Binary mutation flags for driver gene panel
            gene_symbol_col = "hgnc_symbol" if "hgnc_symbol" in df_m.columns else ("gene_symbol" if "gene_symbol" in df_m.columns else None)
            if gene_symbol_col and gene_symbol_col in df_m.columns:
                panel_muts = df_m[df_m[gene_symbol_col].isin(genes)]
                if not panel_muts.empty:
                    pivot_mut = panel_muts.pivot_table(
                        index="subj_id",
                        columns=gene_symbol_col,
                        aggfunc="size",
                        fill_value=0
                    )
                    pivot_mut = (pivot_mut > 0).astype(int)
                    pivot_mut.columns = [f"mut_{g}" for g in pivot_mut.columns]
                    mut_features = mut_features.merge(pivot_mut, on="subj_id", how="left").fillna(0)

    # Ensure all driver gene mutation flags exist as columns
    for g in genes:
        col_name = f"mut_{g}"
        if col_name not in mut_features.columns:
            mut_features[col_name] = 0

    # Unit-specific feature names prevent RSEM measurements being called TPM.
    expression_unit = "TPM"
    if input_profile == "multiomic" and "expression_unit" in df_expression:
        units = set(df_expression.expression_unit.dropna())
        if len(units) != 1 or df_expression.expression_unit.isna().any() or not units.issubset({"TPM", "RSEM_normalized"}):
            raise ValueError("Mixed or unsupported patient expression units")
        expression_unit = next(iter(units))
    expr_prefix = "expr_rsem_" if expression_unit == "RSEM_normalized" else "expr_"
    # Gene expression features per subject
    expr_features = pd.DataFrame({"subj_id": unique_subjs})

    if input_profile == "multiomic" and not df_expression.empty:
        e_subj_col = "subject_key" if "subject_key" in df_expression.columns else ("subject_id" if "subject_id" in df_expression.columns else None)
        if e_subj_col and e_subj_col in df_expression.columns:
            df_e = df_expression.copy()
            df_e["subj_id"] = df_e[e_subj_col]

            gene_col = "hgnc_symbol" if "hgnc_symbol" in df_e.columns else ("gene_symbol" if "gene_symbol" in df_e.columns else None)
            val_col = "tpm" if "tpm" in df_e.columns else ("expression_value" if "expression_value" in df_e.columns else None)

            if gene_col and val_col and gene_col in df_e.columns and val_col in df_e.columns:
                panel_expr = df_e[df_e[gene_col].isin(genes)]
                if not panel_expr.empty:
                    pivot_expr = panel_expr.pivot_table(
                        index="subj_id",
                        columns=gene_col,
                        values=val_col,
                        aggfunc="mean"
                    )
                    pivot_expr.columns = [f"{expr_prefix}{g}" for g in pivot_expr.columns]
                    expr_features = expr_features.merge(pivot_expr, on="subj_id", how="left")

    # Ensure all driver gene expression columns exist
    for g in genes:
        col_name = f"{expr_prefix}{g}"
        if col_name not in expr_features.columns:
            expr_features[col_name] = np.nan

    # Merge all features together onto main subject DataFrame
    dataset = df[["subj_id", "age_at_diagnosis", "target_deceased"]].copy()
    dataset = dataset.merge(mut_features, on="subj_id", how="left")
    dataset = dataset.merge(expr_features, on="subj_id", how="left")

    # Missing measurements stay missing until fold-local pipeline imputation.
    expr_cols = [f"{expr_prefix}{g}" for g in genes]
    excluded_expression = 0
    if input_profile == "multiomic":
        unavailable = [c for c in expr_cols if dataset[c].notna().sum() == 0]
        if unavailable:
            raise ValueError("Multiomic profile requires subject-linked expression for every panel gene; "
                             f"unavailable: {unavailable}. Tissue-level GTEx is not patient expression.")
        if expression_unit == "RSEM_normalized":
            complete = dataset[expr_cols].notna().all(axis=1)
            excluded_expression = int((~complete).sum())
            dataset = dataset.loc[complete].copy()
            if dataset.empty or dataset.target_deceased.nunique() < 2:
                raise ValueError("Patient-linked expression has no complete cohort with both observed outcome classes")

    # Final feature names
    feature_cols = ["age_at_diagnosis", "mutation_count"] + [f"mut_{g}" for g in genes]
    if input_profile == "multiomic":
        feature_cols += expr_cols

    X = dataset[feature_cols].copy()
    y = dataset["target_deceased"].copy()
    X.attrs["input_contract"] = {
        "profile": input_profile, "subjects_input": len(df_subject), "subjects_used": len(X),
        "excluded_missing_or_unknown_outcome": excluded_outcomes,
        "expression_used": input_profile == "multiomic",
        "expression_unit": expression_unit if input_profile == "multiomic" else None,
        "excluded_missing_patient_expression": excluded_expression,
        "age_source": "age_at_diagnosis" if "age_at_diagnosis" in df_subject else "age",
        "mutation_gene_unresolved_rows": int(df_mutation["gene_symbol"].isna().sum()) if "gene_symbol" in df_mutation else None,
        "limitations": ["Research-only observed outcome classification, not time-to-event survival or clinical prognosis.",
                        "Mutation counts reflect the ingested panel/records, not a complete genome-wide burden.",
                        "Cross-study identity, ascertainment and held-out study validation require scientific review."]}

    logger.info("Constructed ML feature matrix X shape=%s, y class distribution:\n%s", X.shape, y.value_counts())
    return X, y, feature_cols
