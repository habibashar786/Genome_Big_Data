# Checkpoint push and remaining workflow review — 2026-11-06

## GitHub checkpoint

The existing branch `codex/research-review-checkpoint-20261104` was fast-forwarded from `d7a165a` to `6ea8488ec9a6755cdbd5487e0ff0c7dba2333113` and pushed to `https://github.com/habibashar786/Genome_Big_Data`. The remote SHA was verified. The commit includes 69 changed paths: deployed fixes, Docker/runtime packaging changes, source retry tooling and verification reports. High-confidence credential-pattern screening found no hits; this is not a security audit.

A separate Git index preserved the active `codex/v2-ui-baseline` checkout and empty main staging area. No merge or force push occurred. Local caches, datasets/models, environment secrets, build dependencies and unrelated seminar material remain excluded. The pushed report records the previous 69 frontend tests, 27 API/data-quality tests and 37 Docker HTTP checks; that historical checkpoint is not rewritten to claim later results.

## Subsequent local testing

Browser testing found that lowercase `significance=pathogenic` and an unknown `significance=typo` both silently displayed the full 16-row AGL cohort. The expected source-text Pathogenic query has 15 rows. Shared-URL filter matching is now case-insensitive for recognized values. Unsupported values fail with a visible error before making an unfiltered API request; choosing a valid filter recovers normally.

Two regressions cover case-insensitive filtering and rejection/recovery of an unknown filter. The new frontend was built and deployed to Docker; real-browser tests verified the unknown-filter alert, correction to the 15-row cohort, and a lowercase shared URL returning those same 15 rows.

The remaining export-recovery edge cases were tested with controlled responses: a temporary export failure and a changed snapshot pin create no download or Blob; a subsequent valid same-snapshot retry creates exactly one correctly named download. This is a component/contract regression, not a claim of a new live Docker outage injection.

The full frontend suite now passes **72 tests** across 16 files. All **24** retained source, serving and policy pins remain unchanged. These follow-up changes and their evidence are local, after the pushed checkpoint.

## Final deployment state

The project remains available at `http://127.0.0.1:3000/results`. Seven of seven monitored services are healthy. All 15 stored DAGs remain paused, and scheduler/DAG processor containers remain exited. Scientific approval, runtime activation and model promotion remain pending/false. No source data, gene-quality threshold or schedule was changed. The same supplement remains pinned to `698979885e03734a2cb32cf0eab95df0daadc50099600412e2c80c6414e95bd2`.

Independent science/accessibility acceptance, missing RSEM/model artifacts, unresolved source failures and planned integrations remain open as documented in the previous workflow review. No full release acceptance or new GitHub CI pass is claimed.

Evidence: `evidence/checkpoint_followup_20261106/` contains the browser query checks, screenshot and final deployment-state receipt. Existing `docker_workflow_review_20261106.md` remains the report for the preceding broader workflow pass.
