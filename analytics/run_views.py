"""
Phase 11 entrypoint: loads gold Parquet into an in-memory SQLite database,
runs every registered view, and materializes each as its own Parquet file
under data_lake/gold/analytics/ -- the concrete data surface a future BI
dashboard (Phase 20+) and Phase 12's ML feature engineering will read from.
"""

from __future__ import annotations

import logging

from data_ingestion.config import settings
from analytics.views import VIEW_REGISTRY, load_gold_into_sqlite

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("analytics.run_views")


def main() -> dict[str, int]:
    conn = load_gold_into_sqlite()
    out_dir = settings.gold_root / "analytics"
    out_dir.mkdir(parents=True, exist_ok=True)

    row_counts: dict[str, int] = {}
    for view_name, view_fn in VIEW_REGISTRY.items():
        df = view_fn(conn)
        out_path = out_dir / f"{view_name}.parquet"
        df.to_parquet(out_path, index=False, compression="snappy")
        row_counts[view_name] = len(df)
        logger.info("Wrote analytics.%s: %s rows -> %s", view_name, len(df), out_path)

    conn.close()
    logger.info("Phase 11 analytics complete: %s views materialized", len(row_counts))
    return row_counts


if __name__ == "__main__":
    main()
