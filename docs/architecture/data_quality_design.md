# Phase 10: Data Quality Design

## Approach: pydantic, not a heavyweight framework
No Great Expectations or Deequ. Consistent with the project's existing style
(`data_ingestion/config.py`'s pydantic Settings, structured logging throughout)
and appropriately scoped for dev-tier volume — depth over breadth, per
ARCHITECTURE.md's decision table.

## Where the gate sits
Per ARCHITECTURE.md's Processing subgraph (`DQ[Data quality gate]`), the gate
runs after Spark analytics and before Serving: `data_quality_gate` is an
Airflow task depending on both `spark_analytics.clinvar_variant_burden` and
`spark_analytics.gtex_full_melt` in `genomeflow_batch_pipeline`.

## The three checks
Each formalizes a metric that earlier phases already computed but only logged
— no check re-derives data; each reads what a connector/promoter/builder
already wrote and applies a threshold.

| Check | Source of truth | Warn | Fail |
|---|---|---|---|
| `reference_build_consistency` | silver Parquet (ensembl, clinvar, gtex_expression) + gold.dim_chromosome — `reference_build` column | n/a | any row != GRCh38 |
| `gene_key_resolution` | gold.fact_variant / gold.fact_expression — `gene_key` nulls, previously only logged by `gold_builder.py` | >1% unresolved | >5% unresolved |
| `silver_drop_rate` | each source's `silver/<source>/_lineage.json` sidecar (`rows_in` vs `rows_out`), written by `BaseSilverPromoter.run()` | >10% dropped | >25% dropped |

## Why GRCh38 has no warn tier
PROJECT_SCOPE.md calls GRCh37/38 mismatch "the most common real-world
genomics join bug." A single wrong-build row silently corrupts any join
against `dim_gene`/`dim_chromosome` — there's no safe partial-tolerance
level, so this check is pass/fail only.

## Output
`run_checks.main()` writes `data_lake/data_quality_reports/latest_report.json`
(a `DataQualityReport`: list of `CheckResult` + computed `overall_status`) and
raises `RuntimeError` on any hard failure, which fails the Airflow task and
therefore the DAG run.

## Testing
`tests/test_data_quality.py` — 5 tests against synthetic silver/gold fixtures
under `tmp_path` (via a `monkeypatch` swap of `data_quality.checks.settings`,
since `Settings` is a frozen dataclass), so these run standalone without
requiring Phases 4-9 to have executed first. Plus one DAG test asserting
`data_quality_gate`'s upstream dependencies.
