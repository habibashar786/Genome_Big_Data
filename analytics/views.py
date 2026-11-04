"""
Phase 11: Analytics layer on top of the Phase 6 gold star schema.

Approach: read gold Parquet via pandas, load into an in-memory SQLite
database, and express every result as a real SQL query (joins, aggregates,
window functions where useful) via pd.read_sql -- no new infra dependency
(sqlite3 is stdlib), genuine SQL demonstration, consistent with the
project's "no infra you haven't earned yet" philosophy (Postgres itself
isn't containerized until Phase 16).

Each view function takes the open sqlite3.Connection (already loaded with
gold tables by `load_gold_into_sqlite`) and returns a pandas DataFrame.
`run_checks.py`-style, this mirrors data_quality/checks.py's one-function-
per-concern structure.

Goes beyond Phase 6's data_modeling/sample_queries.sql (5 single-fact-table
queries) with 8 views, several of which are the project's first queries to
join across more than one fact table.
"""

from __future__ import annotations

import logging
import sqlite3

import pandas as pd

from data_ingestion.config import settings

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("analytics")

_GOLD_TABLES = (
    "dim_chromosome", "dim_gene", "dim_tissue", "dim_study", "dim_subject",
    "fact_variant", "fact_expression", "fact_mutation", "fact_clinical_observation",
)


def load_gold_into_sqlite() -> sqlite3.Connection:
    """Reads every gold Parquet table that exists and loads it into an
    in-memory SQLite database. Tables that don't exist yet (e.g. Ensembl-only
    run before other sources) are simply skipped -- views that need them
    will naturally return empty results rather than erroring."""
    conn = sqlite3.connect(":memory:")
    for table in _GOLD_TABLES:
        path = settings.gold_root / f"{table}.parquet"
        if not path.exists():
            logger.warning("gold.%s not found at %s -- skipping", table, path)
            continue
        df = pd.read_parquet(path)
        df.to_sql(table, conn, index=False)
        logger.info("Loaded gold.%s into sqlite (%s rows)", table, len(df))
    bridge = settings.gold_root/'bridge_variant_gene.parquet'
    if bridge.exists():
        pd.read_parquet(bridge).to_sql('bridge_variant_gene', conn, index=False)
    return conn


# ---------------------------------------------------------------------------
# 1. Per-gene cross-fact rollup -- variant, mutation, and expression combined.
#    The project's first view joining all three fact tables.
# ---------------------------------------------------------------------------
def gene_cross_fact_rollup(conn: sqlite3.Connection) -> pd.DataFrame:
    has_bridge = conn.execute("SELECT 1 FROM sqlite_master WHERE name='bridge_variant_gene'").fetchone()
    variant_links = 'bridge_variant_gene' if has_bridge else 'fact_variant'
    sql = f"""
    WITH variants AS (
        SELECT g.gene_symbol, COUNT(DISTINCT v.variant_key) AS variant_count,
               COUNT(DISTINCT CASE WHEN v.clinical_significance LIKE '%pathogenic%'
                                   THEN v.variant_key END) AS pathogenic_variant_count
        FROM fact_variant v JOIN {variant_links} l ON l.variant_key=v.variant_key JOIN dim_gene g ON g.gene_key=l.gene_key
        GROUP BY g.gene_symbol
    ), mutations AS (
        SELECT g.gene_symbol, COUNT(DISTINCT m.subject_key) AS mutated_subject_count
        FROM fact_mutation m JOIN dim_gene g ON g.gene_key = m.gene_key
        GROUP BY g.gene_symbol
    ), expression AS (
        SELECT g.gene_symbol, ROUND(AVG(e.tpm_value), 3) AS mean_tpm_across_tissues
        FROM fact_expression e JOIN dim_gene g ON g.gene_key = e.gene_key
        GROUP BY g.gene_symbol
    )
    SELECT g.gene_symbol, COALESCE(v.variant_count, 0) AS variant_count,
           COALESCE(v.pathogenic_variant_count, 0) AS pathogenic_variant_count,
           COALESCE(m.mutated_subject_count, 0) AS mutated_subject_count,
           e.mean_tpm_across_tissues
    FROM (SELECT DISTINCT gene_symbol FROM dim_gene) g
    LEFT JOIN variants v ON v.gene_symbol = g.gene_symbol
    LEFT JOIN mutations m ON m.gene_symbol = g.gene_symbol
    LEFT JOIN expression e ON e.gene_symbol = g.gene_symbol
    ORDER BY variant_count DESC, mutated_subject_count DESC
    """
    return pd.read_sql(sql, conn)


# ---------------------------------------------------------------------------
# 2. Survival outcomes by mutation status per gene.
#    Exercises dim_subject.os_status/os_months, unused by any prior query.
# ---------------------------------------------------------------------------
def survival_by_mutation_status(conn: sqlite3.Connection) -> pd.DataFrame:
    sql = """
    WITH mutated_subjects AS (
        SELECT DISTINCT m.subject_key, g.gene_symbol
        FROM fact_mutation m
        JOIN dim_gene g ON g.gene_key = m.gene_key
    )
    SELECT
        ms.gene_symbol,
        CASE WHEN ms.subject_key IS NOT NULL THEN 'mutated' ELSE 'wild_type' END AS mutation_status,
        COUNT(DISTINCT s.subject_key) AS subject_count,
        ROUND(AVG(s.os_months), 2) AS mean_os_months,
        SUM(CASE WHEN s.os_status LIKE '%DECEASED%' THEN 1 ELSE 0 END) AS deceased_count
    FROM dim_subject s
    LEFT JOIN mutated_subjects ms ON ms.subject_key = s.subject_key
    WHERE s.os_months IS NOT NULL
    GROUP BY ms.gene_symbol, mutation_status
    ORDER BY ms.gene_symbol, mutation_status
    """
    return pd.read_sql(sql, conn)


# ---------------------------------------------------------------------------
# 3. Tissue expression profile -- ranked genes per tissue + summary stats.
# ---------------------------------------------------------------------------
def tissue_expression_profile(conn: sqlite3.Connection) -> pd.DataFrame:
    sql = """
    SELECT
        t.tissue_name,
        COUNT(*) AS gene_count,
        ROUND(AVG(e.tpm_value), 3) AS mean_tpm,
        ROUND(MIN(e.tpm_value), 3) AS min_tpm,
        ROUND(MAX(e.tpm_value), 3) AS max_tpm
    FROM fact_expression e
    JOIN dim_tissue t ON t.tissue_key = e.tissue_key
    GROUP BY t.tissue_name
    ORDER BY mean_tpm DESC
    """
    return pd.read_sql(sql, conn)


# ---------------------------------------------------------------------------
# 4. Study-level cohort summary.
# ---------------------------------------------------------------------------
def study_cohort_summary(conn: sqlite3.Connection) -> pd.DataFrame:
    sql = """
    SELECT
        st.study_id,
        st.cancer_type,
        COUNT(DISTINCT m.subject_key) AS subject_count,
        COUNT(*) AS mutation_event_count,
        ROUND(AVG(s.age), 1) AS mean_age
    FROM dim_study st
    LEFT JOIN fact_mutation m ON m.study_key = st.study_key
    LEFT JOIN dim_subject s ON s.subject_key = m.subject_key
    GROUP BY st.study_id, st.cancer_type
    ORDER BY subject_count DESC
    """
    return pd.read_sql(sql, conn)


# ---------------------------------------------------------------------------
# 5. Chromosome-level variant density -- genome-wide view.
# ---------------------------------------------------------------------------
def chromosome_variant_density(conn: sqlite3.Connection) -> pd.DataFrame:
    sql = """
    SELECT
        c.chromosome,
        COUNT(*) AS variant_count,
        ROUND(
            100.0 * SUM(CASE WHEN v.clinical_significance LIKE '%pathogenic%' THEN 1 ELSE 0 END)
            / NULLIF(COUNT(*), 0), 2
        ) AS pathogenic_pct
    FROM fact_variant v
    JOIN dim_chromosome c ON c.chromosome_key = v.chromosome_key
    GROUP BY c.chromosome
    ORDER BY variant_count DESC
    """
    return pd.read_sql(sql, conn)


# ---------------------------------------------------------------------------
# 6. Cross-study driver-gene comparison -- is a gene broad or study-specific?
# ---------------------------------------------------------------------------
def cross_study_driver_gene_comparison(conn: sqlite3.Connection) -> pd.DataFrame:
    sql = """
    SELECT
        g.gene_symbol,
        st.study_id,
        COUNT(DISTINCT m.subject_key) AS mutated_subject_count,
        ROUND(
            100.0 * COUNT(DISTINCT m.subject_key)
            / NULLIF((SELECT COUNT(DISTINCT m2.subject_key)
                       FROM fact_mutation m2 WHERE m2.study_key = st.study_key), 0), 2
        ) AS pct_of_study_cohort
    FROM fact_mutation m
    JOIN dim_gene g ON g.gene_key = m.gene_key
    JOIN dim_study st ON st.study_key = m.study_key
    GROUP BY g.gene_symbol, st.study_id
    ORDER BY g.gene_symbol, pct_of_study_cohort DESC
    """
    return pd.read_sql(sql, conn)


# ---------------------------------------------------------------------------
# 7. Clinical attribute coverage -- from fact_clinical_observation's EAV shape.
# ---------------------------------------------------------------------------
def clinical_attribute_coverage(conn: sqlite3.Connection) -> pd.DataFrame:
    sql = """
    SELECT
        st.study_id,
        co.clinical_attribute_id,
        COUNT(*) AS observation_count,
        COUNT(DISTINCT co.subject_key) AS subject_count
    FROM fact_clinical_observation co
    JOIN dim_study st ON st.study_key = co.study_key
    GROUP BY st.study_id, co.clinical_attribute_id
    ORDER BY st.study_id, observation_count DESC
    """
    return pd.read_sql(sql, conn)


# ---------------------------------------------------------------------------
# 8. Tissue-specificity index -- coefficient of variation of TPM per gene.
#    High CV = tissue-specific; low CV = broadly-expressed ("housekeeping").
# ---------------------------------------------------------------------------
def tissue_specificity_index(conn: sqlite3.Connection) -> pd.DataFrame:
    sql = """
    SELECT
        g.gene_symbol,
        COUNT(*) AS tissue_count,
        ROUND(AVG(e.tpm_value), 3) AS mean_tpm,
        -- SQLite has no STDDEV built in; compute variance manually via the
        -- population-variance identity E[X^2] - E[X]^2, then sqrt for stdev.
        ROUND(
            SQRT(AVG(e.tpm_value * e.tpm_value) - AVG(e.tpm_value) * AVG(e.tpm_value))
            / NULLIF(AVG(e.tpm_value), 0), 3
        ) AS coefficient_of_variation
    FROM fact_expression e
    JOIN dim_gene g ON g.gene_key = e.gene_key
    GROUP BY g.gene_symbol
    HAVING COUNT(*) > 1
    ORDER BY coefficient_of_variation DESC
    """
    return pd.read_sql(sql, conn)


VIEW_REGISTRY: dict[str, callable] = {
    "gene_cross_fact_rollup": gene_cross_fact_rollup,
    "survival_by_mutation_status": survival_by_mutation_status,
    "tissue_expression_profile": tissue_expression_profile,
    "study_cohort_summary": study_cohort_summary,
    "chromosome_variant_density": chromosome_variant_density,
    "cross_study_driver_gene_comparison": cross_study_driver_gene_comparison,
    "clinical_attribute_coverage": clinical_attribute_coverage,
    "tissue_specificity_index": tissue_specificity_index,
}
