# Profiling and validation cleanup — 2026-10-24

Removed 21 temporary targets under `.tools`: browser/deployment/PERF-01 working
directories, redundant consumer copies, generated pytest fixtures and loose test
reports. Their 604 files contained 358,205,293 bytes (341.6 MiB). Unique supporting
content was retained before deletion; the deduplicated payload reduction is about
332.5 MiB, before filesystem/manifest overhead.

All 468 pre-existing files under project-management evidence remain byte-for-byte
unchanged. The current [scientific review packet](evidence/context_perf01_20261024/scientific_evidence_packet.json)
and its supporting evidence remain available. Unique build sources, downloaded
wheels, compiled review UI bundles, test diagnostics and fixtures were archived
under [cleanup evidence](evidence/context_cleanup_20261024/). Duplicate datasets
resolve to their original pinned Gold/annotation artifacts; original XML,
scientific queues, migration evidence and source code remain in place.

The [preservation manifest](evidence/context_cleanup_20261024/preservation_manifest.json)
maps each removed original path to a preserved path and SHA-256. All 604 mappings
were verified after cleanup, including 109 build-input hash references from
historical execution receipts. Original receipts retain their historical paths
and hashes. To reproduce a prior rehearsal, restore its temporary paths from the
mapped copies and verify their hashes before using the saved manifest.

Docker cleanup removed only:

- Unused intermediate image `genomeflow-context-api:perf01-20261024`
  (`sha256:2c61b1fd4cf4548c00021f56605d13bcc6610ccb613d2e784e1c759e63bceffe`).
  Its exact API source and image layer identity were archived first.
- Completed `genomeflow_airflow_init` bootstrap container, verified exited with
  code zero before removal.

The baseline `genomeflow-context-api:review-20261024` and final
`genomeflow-context-api:perf01-final-20261024` images remain for review and
reproducibility. Other container IDs, images, running states and start times
match the pre-cleanup inventory. All Docker volumes remain present. Shared build
cache, rollback images and resources belonging to other projects were retained;
no system-wide prune was used. Image sizes contain shared layers, so no full
1.22 GB image-size disk saving is claimed.

Post-cleanup checks confirm all 100 live data/gate-control file pins unchanged,
all nine fresh schedules paused, and all six independent scientific decisions
unsigned. **The existing gate remains blocked.** PERF-01's prior local resolution
and independent release/scientific approval boundaries remain unchanged.

[Verification receipt](evidence/context_cleanup_20261024/verification.json),
[filesystem cleanup](evidence/context_cleanup_20261024/filesystem_cleanup.json)
and [Docker cleanup](evidence/context_cleanup_20261024/docker_cleanup.json)
record the checks and exact removals.
