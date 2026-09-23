# Phase 11: Analytics Design

## Approach: SQL + pandas, no new infra
Gold Parquet is read via pandas and loaded into an in-memory SQLite database
(`sqlite3`, stdlib). Every analytical result is expressed as a real SQL
query — joins, aggregates, a manual variance/CV calculation — via
`pd.read_sql`, rather than pandas method-chaining. Consistent with the
project's "no infra you haven't earned yet" philosophy: Postgres itself
isn't containerized until Phase 16, so this avoids standing up a database
just to demonstrate SQL analytics.

## Where this sits in the DAG
`analytics_views` runs in parallel with `data_quality_gate`, both depending
on `spark_analytics.clinvar_variant_burden` and `spark_analytics.gtex_full_melt`
(both only read gold tables the Spark tasks may touch; neither depends on
the other).

## The eight views
Goes beyond Phase 6's `data_modeling/sample_queries.sql` (5 single-fact-table
queries). Several of these are the project's first queries joining across
more than one fact table.

| # | View | Facts joined | Notable technique |
|---|---|---|---|
| 1 | `gene_cross_fact_rollup` | variant + mutation + expression | first 3-fact-table join in the project |
| 2 | `survival_by_mutation_status` | mutation + subject | exercises `os_status`/`os_months`, unused until now |
| 3 | `tissue_expression_profile` | expression + tissue | per-tissue summary stats |
| 4 | `study_cohort_summary` | mutation + subject + study | cohort-level rollup |
| 5 | `chromosome_variant_density` | variant + chromosome | genome-wide, coarser grain than Phase 6's per-gene query |
| 6 | `cross_study_driver_gene_comparison` | mutation + gene + study | correlated subquery for % of cohort |
| 7 | `clinical_attribute_coverage` | clinical_observation + study | EAV-shape coverage/completeness view |
| 8 | `tissue_specificity_index` | expression + gene | coefficient of variation via `E[X^2] - E[X]^2` (SQLite has no built-in STDDEV) |

## Output
`run_views.main()` materializes each view as its own Parquet file under
`data_lake/gold/analytics/<view_name>.parquet` — the concrete data surface
a future BI dashboard (Phase 20+) and Phase 12's ML feature engineering
will read from, rather than each building its own ad hoc queries.

## Explicitly out of scope
Any dashboard UI itself. Populating `dim_time`/`last_evaluated_date_key` —
a pre-existing gap from Phase 6 (never populated by `gold_builder.py`),
flagged here as not Phase 11's responsibility, for a future phase to fix.

## Testing
`tests/test_analytics_views.py` — 9 tests against a small, hand-built star
schema in an in-memory SQLite database (not real gold data), so these run
standalone without requiring Phases 4-10 to have executed first. Covers
every view plus the view registry's completeness.
