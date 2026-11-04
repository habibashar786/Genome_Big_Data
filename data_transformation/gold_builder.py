"""
Silver -> gold: builds the star schema (dim_gene, dim_chromosome, dim_tissue,
dim_study, dim_subject, dim_time; fact_variant, fact_expression, fact_mutation,
fact_clinical_observation) defined in data_modeling/schema.sql, and writes it
as Parquet under data_lake/gold/.

Why pandas here and not Spark: GTEx's median-by-tissue silver data (this
project's dev-tier default) is small enough to melt in pandas. If
GTEX_FILE_MODE=full_per_sample, the expression melt below is skipped with a
warning -- that reshape is exactly what Phase 7's PySpark job replaces this
step with, at the scale where pandas stops being appropriate. The gold
*schema* doesn't change between the two; only the engine that builds
fact_expression does.

Gene linkage across sources is via gene_symbol (see docs/architecture/data_model.md
for why, and its known limitation). Rows that don't resolve to a dim_gene entry
get gene_key = NULL rather than being silently dropped -- this is directly
queryable via sample_queries.sql's query #5.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

import pandas as pd

from data_ingestion.config import settings

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("gold_builder")

# Curated subset of TCGA clinical attributes pivoted into dim_subject.
# Everything else stays in fact_clinical_observation (see design doc).
_PIVOT_ATTRS = {
    "AGE": "age",
    "SEX": "sex",
    "OS_STATUS": "os_status",
    "OS_MONTHS": "os_months",
    "AJCC_PATHOLOGIC_TUMOR_STAGE": "cancer_stage",
}

_STUDY_CANCER_TYPE = {
    "brca_tcga_pan_can_atlas_2018": "Breast invasive carcinoma",
    "luad_tcga_pan_can_atlas_2018": "Lung adenocarcinoma",
    "gbm_tcga_pan_can_atlas_2018": "Glioblastoma multiforme",
}


def _read_silver(source_name: str) -> pd.DataFrame:
    path = settings.silver_root / source_name
    if not path.exists():
        logger.warning("No silver data found for %s at %s -- skipping", source_name, path)
        return pd.DataFrame()
    return pd.read_parquet(path)


def _write_gold(df: pd.DataFrame, table_name: str) -> None:
    out_dir = settings.gold_root
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{table_name}.parquet"
    df.to_parquet(out_path, index=False, compression="snappy")
    logger.info("Wrote gold.%s: %s rows -> %s", table_name, len(df), out_path)

    if settings.database_url:
        _load_to_postgres(df, table_name)


def _load_to_postgres(df: pd.DataFrame, table_name: str) -> None:
    try:
        from sqlalchemy import create_engine
    except ImportError:
        logger.warning("DATABASE_URL is set but sqlalchemy isn't installed -- skipping Postgres load")
        return
    engine = create_engine(settings.database_url)
    df.to_sql(table_name, engine, if_exists="append", index=False)
    logger.info("Loaded %s rows into Postgres table %s", len(df), table_name)


def build_dim_chromosome(ensembl_silver: pd.DataFrame) -> pd.DataFrame:
    dim = ensembl_silver[["chromosome", "reference_build"]].drop_duplicates().reset_index(drop=True)
    dim.insert(0, "chromosome_key", dim.index + 1)
    return dim


def build_dim_gene(ensembl_silver: pd.DataFrame, dim_chromosome: pd.DataFrame) -> pd.DataFrame:
    dim = ensembl_silver.drop_duplicates(subset="ensembl_gene_id").merge(
        dim_chromosome, on=["chromosome", "reference_build"], how="left"
    )
    dim = dim[[
        "ensembl_gene_id", "gene_symbol", "chromosome_key",
        "start_position", "end_position", "strand", "gene_biotype",
    ]].reset_index(drop=True)
    dim.insert(0, "gene_key", dim.index + 1)
    return dim


def _dedup_gene_symbol_lookup(dim_gene: pd.DataFrame) -> pd.DataFrame:
    """dim_gene is keyed by ensembl_gene_id (its natural key) and correctly
    keeps every real gene, including the 484 gene_symbol values shared by
    multiple genes in this dataset (mostly non-coding RNA families like
    Y_RNA, which has 756 rows sharing one symbol -- a real, documented
    genomics data-quality issue, not a bug: see docs/architecture/data_model.md's
    gene-symbol-aliasing note). But fact tables here link via gene_symbol
    (ClinVar/cBioPortal only report symbols, not ensembl_gene_id), and
    merging directly on a non-unique key fans out every matching row --
    silently multiplying fact_variant/fact_mutation row counts. This
    produces a deduped symbol -> gene_key lookup (first match kept) for
    those merges specifically, so dim_gene itself stays complete while
    symbol-joined facts stay 1:1."""
    before = dim_gene["gene_symbol"].duplicated().sum()
    if before:
        logger.warning(
            "%s/%s dim_gene rows share a gene_symbol with another row -- using "
            "first match only for symbol-based fact joins (fact_variant, "
            "fact_mutation). dim_gene itself is unaffected.", before, len(dim_gene),
        )
    return dim_gene[["gene_key", "gene_symbol"]].drop_duplicates(subset="gene_symbol", keep="first")


def build_dim_tissue(gtex_silver: pd.DataFrame) -> pd.DataFrame:
    id_cols = {"ensembl_gene_id_versioned", "ensembl_gene_id", "gene_symbol", "reference_build", "gtex_file_mode"}
    tissue_cols = [c for c in gtex_silver.columns if c not in id_cols]
    dim = pd.DataFrame({"tissue_name": tissue_cols})
    dim.insert(0, "tissue_key", dim.index + 1)
    return dim


def build_dim_study(cbio_clinical: pd.DataFrame, cbio_mutation: pd.DataFrame) -> pd.DataFrame:
    study_ids = pd.concat([
        cbio_clinical.get("study_id", pd.Series(dtype=str)),
        cbio_mutation.get("study_id", pd.Series(dtype=str)),
    ]).dropna().unique()
    dim = pd.DataFrame({"study_id": study_ids})
    dim["cancer_type"] = dim["study_id"].map(_STUDY_CANCER_TYPE)
    dim["source_system"] = "cBioPortal"
    dim.insert(0, "study_key", dim.index + 1)
    return dim


def build_dim_subject(cbio_clinical: pd.DataFrame) -> pd.DataFrame:
    if cbio_clinical.empty:
        return pd.DataFrame(columns=[
            "subject_key", "subject_id", "source_system", "sex", "age",
            "os_status", "os_months", "cancer_stage",
        ])
    identity = ["study_id", "patientId"] if "study_id" in cbio_clinical else ["patientId"]
    subjects = cbio_clinical[identity].drop_duplicates().rename(columns={"patientId": "subject_id"})
    subjects["source_system"] = "cBioPortal"

    pivoted = cbio_clinical[cbio_clinical["clinicalAttributeId"].isin(_PIVOT_ATTRS)].pivot_table(
        index=identity, columns="clinicalAttributeId", values="value", aggfunc="first"
    ).rename(columns=_PIVOT_ATTRS).reset_index().rename(columns={"patientId": "subject_id"})

    dim = subjects.merge(pivoted, on=[c.replace("patientId", "subject_id") for c in identity], how="left", validate="one_to_one")
    for col in ("age", "sex", "os_status", "os_months", "cancer_stage"):
        if col not in dim.columns:
            dim[col] = None
    dim["age"] = pd.to_numeric(dim["age"], errors="coerce")
    dim["os_months"] = pd.to_numeric(dim["os_months"], errors="coerce")
    dim = dim.reset_index(drop=True)
    dim.insert(0, "subject_key", dim.index + 1)
    return dim


def _extract_gene_symbol(mutation_df: pd.DataFrame) -> pd.Series:
    """cBioPortal mutation records may carry the gene symbol as a flat
    'hugoGeneSymbol' column or nested under a 'gene' object, depending on
    API projection. Handle both rather than assuming one shape."""
    if "hugoGeneSymbol" in mutation_df.columns:
        return mutation_df["hugoGeneSymbol"]
    if "gene" in mutation_df.columns:
        return mutation_df["gene"].apply(
            lambda g: g.get("hugoGeneSymbol") if isinstance(g, dict) else None
        )
    raise ValueError(
        "Could not find a gene symbol column in cBioPortal mutation data "
        "(looked for 'hugoGeneSymbol' and nested 'gene.hugoGeneSymbol'). "
        f"Available columns: {list(mutation_df.columns)}"
    )


def build_fact_variant(clinvar_silver: pd.DataFrame, dim_chromosome: pd.DataFrame, dim_gene: pd.DataFrame) -> pd.DataFrame:
    if clinvar_silver.empty:
        return pd.DataFrame()
    fact = clinvar_silver.merge(dim_chromosome, on=["chromosome", "reference_build"], how="left")
    fact = fact.merge(_dedup_gene_symbol_lookup(dim_gene), on="gene_symbol", how="left")
    fact = fact[[
        "variation_id", "chromosome_key", "gene_key", "position_vcf",
        "ref_allele_vcf", "alt_allele_vcf", "variant_type", "clinical_significance",
        "clin_sig_simple", "review_status", "rsid", "number_submitters",
    ] + [name for name in ("phenotype_list", "allele_frequency") if name in fact]].reset_index(drop=True)
    fact.insert(0, "variant_key", fact.index + 1)

    unresolved = fact["gene_key"].isna().sum()
    if unresolved:
        logger.info(
            "%s/%s fact_variant rows have no gene_key (gene_symbol did not "
            "resolve against dim_gene) -- see sample_queries.sql #5", unresolved, len(fact),
        )
    return fact


def build_fact_expression(gtex_silver: pd.DataFrame, dim_gene: pd.DataFrame, dim_tissue: pd.DataFrame) -> pd.DataFrame:
    if gtex_silver.empty:
        return pd.DataFrame()
    mode = gtex_silver["gtex_file_mode"].iloc[0]
    if mode != "median_by_tissue":
        logger.warning(
            "gtex_file_mode=%s -- skipping pandas-based fact_expression build. "
            "This reshape is Phase 7's Spark job at that scale.", mode,
        )
        return pd.DataFrame()

    long_df = gtex_silver.melt(
        id_vars=["ensembl_gene_id", "gene_symbol", "gtex_file_mode"],
        value_vars=list(dim_tissue["tissue_name"]),
        var_name="tissue_name", value_name="tpm_value",
    )
    long_df = long_df.merge(dim_gene[["gene_key", "ensembl_gene_id"]], on="ensembl_gene_id", how="left")
    long_df = long_df.merge(dim_tissue, on="tissue_name", how="left")
    fact = long_df[["gene_key", "tissue_key", "tpm_value", "gtex_file_mode"]].reset_index(drop=True)
    fact.insert(0, "expression_key", fact.index + 1)
    return fact


def build_fact_mutation(cbio_mutation: pd.DataFrame, dim_subject: pd.DataFrame, dim_study: pd.DataFrame, dim_gene: pd.DataFrame) -> pd.DataFrame:
    if cbio_mutation.empty:
        return pd.DataFrame()
    df = cbio_mutation.copy()
    df["gene_symbol"] = _extract_gene_symbol(df)

    subject_cols = ["subject_key", "subject_id"] + (["study_id"] if "study_id" in dim_subject else [])
    fact = df.merge(
        dim_subject[subject_cols], left_on=["patientId"] + (["study_id"] if "study_id" in dim_subject else []),
        right_on=["subject_id"] + (["study_id"] if "study_id" in dim_subject else []), how="left", validate="many_to_one"
    ).merge(
        dim_study[["study_key", "study_id"]], on="study_id", how="left"
    ).merge(
        _dedup_gene_symbol_lookup(dim_gene), on="gene_symbol", how="left"
    )
    fact = fact[["subject_key", "study_key", "gene_key", "proteinChange", "mutationType"]].rename(
        columns={"proteinChange": "protein_change", "mutationType": "mutation_type"}
    ).reset_index(drop=True)
    fact.insert(0, "mutation_key", fact.index + 1)
    return fact


def build_fact_clinical_observation(cbio_clinical: pd.DataFrame, dim_subject: pd.DataFrame, dim_study: pd.DataFrame) -> pd.DataFrame:
    if cbio_clinical.empty:
        return pd.DataFrame()
    remaining = cbio_clinical[~cbio_clinical["clinicalAttributeId"].isin(_PIVOT_ATTRS)]
    subject_cols = ["subject_key", "subject_id"] + (["study_id"] if "study_id" in dim_subject else [])
    fact = remaining.merge(
        dim_subject[subject_cols], left_on=["patientId"] + (["study_id"] if "study_id" in dim_subject else []),
        right_on=["subject_id"] + (["study_id"] if "study_id" in dim_subject else []), how="left", validate="many_to_one"
    ).merge(dim_study[["study_key", "study_id"]], on="study_id", how="left")
    fact = fact[["subject_key", "study_key", "clinicalAttributeId", "value"]].rename(
        columns={"clinicalAttributeId": "clinical_attribute_id"}
    ).reset_index(drop=True)
    fact.insert(0, "observation_key", fact.index + 1)
    return fact


def main() -> None:
    ensembl = _read_silver("ensembl")
    clinvar = _read_silver("clinvar")
    cbio_clinical = _read_silver("cbioportal_clinical")
    cbio_mutation = _read_silver("cbioportal_mutation")
    gtex = _read_silver("gtex_expression")

    if ensembl.empty:
        raise RuntimeError("dim_gene depends on Ensembl silver data -- run Phase 4/5 for Ensembl first.")

    dim_chromosome = build_dim_chromosome(ensembl)
    dim_gene = build_dim_gene(ensembl, dim_chromosome)
    dim_tissue = build_dim_tissue(gtex) if not gtex.empty else pd.DataFrame(columns=["tissue_key", "tissue_name"])
    dim_study = build_dim_study(cbio_clinical, cbio_mutation)
    dim_subject = build_dim_subject(cbio_clinical)

    for name, df in [
        ("dim_chromosome", dim_chromosome), ("dim_gene", dim_gene),
        ("dim_tissue", dim_tissue), ("dim_study", dim_study), ("dim_subject", dim_subject),
    ]:
        _write_gold(df, name)

    fact_variant = build_fact_variant(clinvar, dim_chromosome, dim_gene)
    reference_dir = os.getenv('GENOMEFLOW_RECONCILE_REFERENCE_DIR')
    if reference_dir:
        from data_transformation.gene_reconciliation import (
            expression_review,
            load_reference,
            reconcile_variants,
        )
        reference, manifest = load_reference(Path(reference_dir))
        fact_variant, bridge, audit = reconcile_variants(fact_variant, clinvar, dim_gene, reference, manifest)
        ncbi_dir=os.getenv('GENOMEFLOW_NCBI_REFERENCE_DIR')
        if ncbi_dir:
            from data_transformation.ncbi_reconciliation import (
                load_reference as load_ncbi,
            )
            from data_transformation.ncbi_reconciliation import refine
            ncbi_reference,ncbi_manifest=load_ncbi(Path(ncbi_dir))
            fact_variant,bridge,audit=refine(fact_variant,bridge,audit,dim_gene,ncbi_reference,ncbi_manifest,clinvar)
        _write_gold(bridge, 'bridge_variant_gene')
        _write_gold(audit, 'variant_gene_audit')
        from data_transformation.structural_reconciliation import (
            archive_review,
            structural_candidates,
        )
        queue=expression_review(gtex,dim_gene)
        archive_dir=os.getenv('GENOMEFLOW_ENSEMBL_ARCHIVE_DIR')
        if archive_dir:
            queue=archive_review(queue,Path(archive_dir),dim_gene)
        _write_gold(queue,'expression_identifier_review')
        candidates,structural_audit=structural_candidates(fact_variant,clinvar,dim_gene)
        _write_gold(candidates,'variant_interval_gene_candidate')
        if ncbi_dir:
            from data_transformation.ncbi_reconciliation import (
                structural_review_buckets,
            )
            structural_audit=structural_review_buckets(structural_audit,audit)
        _write_gold(structural_audit,'variant_structural_review')
        if os.getenv('GENOMEFLOW_APPLICABILITY_REVIEW')=='true':
            from data_transformation.annotation_applicability import (
                build_review,
                validate_review,
            )
            tables=build_review(fact_variant,audit,dim_gene,clinvar,ncbi_reference,ncbi_manifest)
            validate_review(fact_variant,audit,dim_gene,*tables)
            for name,frame in zip(('variant_description_review','variant_source_gene_mention','variant_entity_annotation','variant_applicability_review'),tables):
                _write_gold(frame,name)
            if os.getenv('GENOMEFLOW_STRUCTURAL_EFFECT_REVIEW')=='true':
                from data_transformation.structural_effect_review import (
                    build_effect_review,
                    validate_effect_review,
                )
                geometry,effects=build_effect_review(fact_variant,dim_gene,clinvar,candidates,structural_audit,ncbi_manifest['retrieved_utc'][:10])
                validate_effect_review(fact_variant,dim_gene,clinvar,candidates,structural_audit,geometry,effects)
                _write_gold(geometry,'variant_gene_structural_geometry')
                _write_gold(effects,'variant_structural_effect_review')


    fact_expression = build_fact_expression(gtex, dim_gene, dim_tissue)
    fact_mutation = build_fact_mutation(cbio_mutation, dim_subject, dim_study, dim_gene)
    fact_clinical_observation = build_fact_clinical_observation(cbio_clinical, dim_subject, dim_study)

    for name, df in [
        ("fact_variant", fact_variant), ("fact_expression", fact_expression),
        ("fact_mutation", fact_mutation), ("fact_clinical_observation", fact_clinical_observation),
    ]:
        if not df.empty:
            _write_gold(df, name)
        else:
            logger.warning("%s is empty -- skipped (upstream silver data missing?)", name)


if __name__ == "__main__":
    main()
