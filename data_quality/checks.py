"""
Phase 10 data quality checks.

These formalize metrics that Phases 5-6 already computed but only logged:
  - gold_builder.py's unresolved gene_key count (fact_variant, fact_expression)
  - silver_promoters.py's dropped-row counts (captured in each source's
    silver/_lineage.json sidecar written by BaseSilverPromoter.run())
  - GRCh38 consistency, previously only enforced implicitly at ingestion
    (ClinVar's Assembly filter, Ensembl/GTEx's hardcoded reference_build)

Each check reads already-written silver/gold Parquet + lineage JSON -- no
data quality check here re-derives what a connector or promoter already
computed; it thresholds it.
"""

from __future__ import annotations

import json
import logging

import pandas as pd

from data_ingestion.config import settings
from data_quality.models import CheckResult

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("data_quality")

# Thresholds are dev-tier defaults, documented here rather than buried in code.
GENE_RESOLUTION_WARN_PCT = 1.0   # warn if >1% of rows fail to resolve a gene_key
GENE_RESOLUTION_FAIL_PCT = 5.0   # fail if >5%
SILVER_DROP_WARN_PCT = 10.0      # warn if a source drops >10% of rows in promotion
SILVER_DROP_FAIL_PCT = 25.0      # fail if >25%

_SILVER_SOURCES_WITH_REFERENCE_BUILD = ("ensembl", "clinvar", "gtex_expression")
_GOLD_TABLES_WITH_REFERENCE_BUILD = ("dim_chromosome",)


def check_reference_build_consistency() -> list[CheckResult]:
    """Every row of every source/table that carries reference_build must be
    GRCh38 -- the most common real-world genomics join bug (PROJECT_SCOPE.md)."""
    results: list[CheckResult] = []

    for source in _SILVER_SOURCES_WITH_REFERENCE_BUILD:
        path = settings.silver_root / source
        if not path.exists():
            results.append(CheckResult(
                check_name="reference_build_consistency", status="warn",
                details=f"No silver data found for {source} -- skipped", source=source,
            ))
            continue
        df = pd.read_parquet(path, columns=["reference_build"])
        bad = df[df["reference_build"] != "GRCh38"]
        if bad.empty:
            results.append(CheckResult(
                check_name="reference_build_consistency", status="pass",
                details=f"All {len(df)} rows are GRCh38", actual_value=0, source=source,
            ))
        else:
            results.append(CheckResult(
                check_name="reference_build_consistency", status="fail",
                details=f"{len(bad)}/{len(df)} rows are NOT GRCh38 "
                         f"(found: {sorted(bad['reference_build'].unique())})",
                actual_value=len(bad), threshold=0, source=source,
            ))

    for table in _GOLD_TABLES_WITH_REFERENCE_BUILD:
        path = settings.gold_root / f"{table}.parquet"
        if not path.exists():
            results.append(CheckResult(
                check_name="reference_build_consistency", status="warn",
                details=f"No gold table {table} found -- skipped", source=f"gold.{table}",
            ))
            continue
        df = pd.read_parquet(path, columns=["reference_build"])
        bad = df[df["reference_build"] != "GRCh38"]
        status = "pass" if bad.empty else "fail"
        results.append(CheckResult(
            check_name="reference_build_consistency", status=status,
            details=(f"All {len(df)} rows are GRCh38" if bad.empty
                      else f"{len(bad)}/{len(df)} rows are NOT GRCh38"),
            actual_value=len(bad), threshold=0, source=f"gold.{table}",
        ))

    return results


def _resolution_check(table_name: str) -> CheckResult:
    path = settings.gold_root / f"{table_name}.parquet"
    if not path.exists():
        return CheckResult(
            check_name="gene_key_resolution", status="warn",
            details=f"No gold table {table_name} found -- skipped", source=f"gold.{table_name}",
        )
    df = pd.read_parquet(path, columns=["gene_key"])
    if df.empty:
        return CheckResult(
            check_name="gene_key_resolution", status="warn",
            details=f"gold.{table_name} is empty -- skipped", source=f"gold.{table_name}",
        )
    audit_path = settings.gold_root / 'variant_gene_audit.parquet'
    bridge_path = settings.gold_root / 'bridge_variant_gene.parquet'
    if table_name == 'fact_variant' and (audit_path.exists() or bridge_path.exists()):
        from data_transformation.gene_reconciliation import bridge_coverage
        try:
            complete = bridge_coverage(pd.read_parquet(path), pd.read_parquet(bridge_path),
                                       pd.read_parquet(audit_path), pd.read_parquet(settings.gold_root/'dim_gene.parquet'))
        except (ValueError, KeyError, FileNotFoundError) as error:
            return CheckResult(check_name='gene_link_integrity', status='fail', details=str(error),
                               source='gold.fact_variant', threshold=0)
        unresolved_pct = 100*int((~complete).sum())/len(df)
        status = 'fail' if unresolved_pct > GENE_RESOLUTION_FAIL_PCT else 'warn' if unresolved_pct > GENE_RESOLUTION_WARN_PCT else 'pass'
        return CheckResult(check_name='gene_key_resolution', status=status,
            details=f'{unresolved_pct:.2f}% of all {len(df)} variants lack complete audited gene links; '
                    f'{int(df.gene_key.isna().sum())} scalar gene keys remain null, including multi-gene variants. '
                    'All source rows remain in the denominator; non-gene annotations and partial/ambiguous matches remain unresolved.',
            actual_value=round(unresolved_pct, 2), threshold=GENE_RESOLUTION_FAIL_PCT, source='gold.fact_variant')
    unresolved_pct = (df["gene_key"].isna().sum() / len(df)) * 100
    if unresolved_pct > GENE_RESOLUTION_FAIL_PCT:
        status = "fail"
    elif unresolved_pct > GENE_RESOLUTION_WARN_PCT:
        status = "warn"
    else:
        status = "pass"
    detail_suffix = ""
    if table_name == "fact_variant":
        clinvar_path = settings.silver_root / "clinvar"
        dim_gene_path = settings.gold_root / "dim_gene.parquet"
        if clinvar_path.exists() and dim_gene_path.exists():
            clinvar = pd.read_parquet(clinvar_path, columns=["gene_symbol"])
            known_symbols = set(pd.read_parquet(dim_gene_path, columns=["gene_symbol"])["gene_symbol"].dropna())
            unmatched = clinvar[~clinvar["gene_symbol"].isin(known_symbols)]
            detail_suffix = (
                f" Diagnostic: {len(unmatched)} ClinVar rows have non-empty symbols absent from dim_gene; "
                "they require an auditable cross-reference review and are not auto-aliased."
            )
    elif table_name == "fact_expression":
        gtex_path = settings.silver_root / "gtex_expression"
        dim_gene_path = settings.gold_root / "dim_gene.parquet"
        if gtex_path.exists() and dim_gene_path.exists():
            gtex = pd.read_parquet(gtex_path, columns=["ensembl_gene_id"])
            known_ids = set(pd.read_parquet(dim_gene_path, columns=["ensembl_gene_id"])["ensembl_gene_id"].dropna())
            unmatched = int((~gtex["ensembl_gene_id"].isin(known_ids)).sum())
            detail_suffix = (
                f" Diagnostic: {unmatched} GTEx Ensembl IDs are absent from dim_gene; "
                "they require reference-release reconciliation and are not auto-mapped."
            )

    return CheckResult(
        check_name="gene_key_resolution", status=status,
        details=f"{unresolved_pct:.2f}% of {table_name} rows have no gene_key "
                f"(source identifier did not resolve against dim_gene).{detail_suffix}",
        actual_value=round(unresolved_pct, 2), threshold=GENE_RESOLUTION_FAIL_PCT,
        source=f"gold.{table_name}",
    )


def check_gene_key_resolution() -> list[CheckResult]:
    """Formalizes gold_builder.py's unresolved gene_key metric (previously
    logged only) for fact_variant and fact_expression."""
    return [_resolution_check("fact_variant"), _resolution_check("fact_expression")]


def check_silver_drop_rates() -> list[CheckResult]:
    """Reads each source's _lineage.json sidecar (written by
    BaseSilverPromoter.run()) and thresholds the drop rate between bronze
    rows_in and silver rows_out -- covers both transform-time drops
    (non-numeric coordinates, out-of-scope structural variants) and
    dedup drops, without recomputing anything already captured."""
    results: list[CheckResult] = []
    if not settings.silver_root.exists():
        return results
    for source_dir in sorted(p for p in settings.silver_root.iterdir() if p.is_dir()):
        lineage_path = source_dir / "_lineage.json"
        if not lineage_path.exists():
            continue
        lineage = json.loads(lineage_path.read_text())
        rows_in = lineage["rows_in"]
        rows_out = lineage["rows_out"]
        if rows_in == 0:
            results.append(CheckResult(
                check_name="silver_drop_rate", status="warn",
                details=f"{lineage['source_name']}: rows_in is 0 -- skipped",
                source=lineage["source_name"],
            ))
            continue
        drop_pct = ((rows_in - rows_out) / rows_in) * 100
        if drop_pct > SILVER_DROP_FAIL_PCT:
            status = "fail"
        elif drop_pct > SILVER_DROP_WARN_PCT:
            status = "warn"
        else:
            status = "pass"
        results.append(CheckResult(
            check_name="silver_drop_rate", status=status,
            details=f"{lineage['source_name']}: dropped {drop_pct:.2f}% of rows "
                    f"promoting bronze -> silver ({rows_in} in -> {rows_out} out)",
            actual_value=round(drop_pct, 2), threshold=SILVER_DROP_FAIL_PCT,
            source=lineage["source_name"],
        ))
    return results


def check_annotation_applicability() -> list[CheckResult]:
    import os
    names=('variant_description_review','variant_source_gene_mention','variant_entity_annotation','variant_applicability_review')
    paths=[settings.gold_root/(name+'.parquet') for name in names]
    if os.getenv('GENOMEFLOW_APPLICABILITY_REVIEW')!='true' and not any(path.exists() for path in paths):
        return []
    try:
        from data_transformation.annotation_applicability import validate_review
        validate_review(pd.read_parquet(settings.gold_root/'fact_variant.parquet'),
            pd.read_parquet(settings.gold_root/'variant_gene_audit.parquet'),pd.read_parquet(settings.gold_root/'dim_gene.parquet'),
            *(pd.read_parquet(path) for path in paths))
    except (ValueError,KeyError,FileNotFoundError,TypeError) as error:
        return [CheckResult(check_name='annotation_applicability_integrity',status='fail',details=str(error),source='gold.variant_applicability_review',threshold=0)]
    return [CheckResult(check_name='annotation_applicability_integrity',status='pass',details='All variants and descriptive/entity tokens covered; no review credit or gene projection; independent applicability/effect review remains open.',source='gold.variant_applicability_review',threshold=0)]


def check_structural_effect_review() -> list[CheckResult]:
    import os
    names=('variant_gene_structural_geometry','variant_structural_effect_review')
    paths=[settings.gold_root/(name+'.parquet') for name in names]
    if os.getenv('GENOMEFLOW_STRUCTURAL_EFFECT_REVIEW')!='true' and not any(path.exists() for path in paths):return []
    try:
        from data_transformation.structural_effect_review import validate_effect_review
        validate_effect_review(pd.read_parquet(settings.gold_root/'fact_variant.parquet'),pd.read_parquet(settings.gold_root/'dim_gene.parquet'),
            pd.read_parquet(settings.silver_root/'clinvar'),pd.read_parquet(settings.gold_root/'variant_interval_gene_candidate.parquet'),
            pd.read_parquet(settings.gold_root/'variant_structural_review.parquet'),*(pd.read_parquet(path) for path in paths))
    except (ValueError,KeyError,FileNotFoundError,TypeError) as error:
        return [CheckResult(check_name='structural_effect_review_integrity',status='fail',details=str(error),source='gold.variant_structural_effect_review',threshold=0)]
    return [CheckResult(check_name='structural_effect_review_integrity',status='pass',details='Structural geometry and review findings match retained interval evidence; no functional effect, quality credit or independent approval asserted.',source='gold.variant_structural_effect_review',threshold=0)]


def run_all_checks() -> list[CheckResult]:
    results: list[CheckResult] = []
    results.extend(check_reference_build_consistency())
    results.extend(check_gene_key_resolution())
    results.extend(check_silver_drop_rates())
    results.extend(check_annotation_applicability())
    results.extend(check_structural_effect_review())
    return results
