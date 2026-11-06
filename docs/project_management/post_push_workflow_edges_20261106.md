# Shared-URL checkpoint and further workflow checks — 2026-11-06

The shared-URL fix and 72-test verification packet were pushed to `codex/research-review-checkpoint-20261104` as commit `14fb86b2b1fac2a251509dc476c82aac0323c473`, following `6ea8488`. The remote SHA was verified. Eight changed paths passed whitespace and high-confidence credential-pattern screening with no credential hits. The active `codex/v2-ui-baseline` checkout and empty main index were preserved.

Subsequent real-browser checks against the Docker deployment passed without identifying another issue:

- From `/variants?gene=AGL&significance=Pathogenic`, opening the 1108 evidence link and using browser Back restores the same URL, AGL search and 15-row filtered cohort.
- Selecting Population frequencies in graph 1108 changes the view, while Download graph JSON still exports the full evidence payload. The downloaded JSON matches the complete Docker API response exactly: 21 nodes, 20 edges, and all six node kinds, including pathways, phenotypes and source entities. View filtering does not silently remove evidence from the research export.

Evidence is retained in `evidence/post_push_edges_20261106/` and included in a follow-on verification checkpoint. The broader 72-test result remains the latest automated suite; no new code change required another suite run in this continuation. No full release acceptance, new scientific validation or GitHub Actions pass is claimed.

Final checks confirm 7/7 monitored services healthy, all 15 DAGs paused, scheduler and DAG processor stopped, and scientific approval/runtime activation false. The same biological supplement remains pinned. No dataset, model, source-release decision, threshold or schedule was changed. Missing models/RSEM data, unresolved source evidence, independent acceptance and planned integrations remain open.
