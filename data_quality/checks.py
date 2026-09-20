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
    unresolved_pct = (df["gene_key"].isna().sum() / len(df)) * 100
    if unresolved_pct > GENE_RESOLUTION_FAIL_PCT:
        status = "fail"
    elif unresolved_pct > GENE_RESOLUTION_WARN_PCT:
        status = "warn"
    else:
        status = "pass"
    return CheckResult(
        check_name="gene_key_resolution", status=status,
        details=f"{unresolved_pct:.2f}% of {table_name} rows have no gene_key "
                f"(gene_symbol did not resolve against dim_gene)",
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


def run_all_checks() -> list[CheckResult]:
    results: list[CheckResult] = []
    results.extend(check_reference_build_consistency())
    results.extend(check_gene_key_resolution())
    results.extend(check_silver_drop_rates())
    return results
