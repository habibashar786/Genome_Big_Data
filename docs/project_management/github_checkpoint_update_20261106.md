# GitHub checkpoint update — 2026-11-06

This update continues `codex/research-review-checkpoint-20261104` from checkpoint `d7a165a`. It captures the current source fixes and local verification reports, not scientific approval or runtime activation.

The deployed workflow fixes preserve gene/significance filters in shareable URLs, retain combined/conflicting source classifications returned by the API, map VUS searches to Uncertain significance, and include the modules needed by Docker's read-only data-quality endpoint. The current API/UI and local supporting stack were deployed for bounded researcher/student evaluation. All 15 DAGs remain paused and the scheduler/DAG processor remain stopped. Models and post-gate analytics remain unconfigured.

Verification: 69 frontend tests, 27 API/data-quality tests, 37 Docker HTTP checks, browser pagination and exact complete-export parity, missing-record recovery, keyboard inspection and narrow/desktop layouts. See [the workflow review](docker_workflow_review_20261106.md) and [deployment report](full_local_deployment_review_20261105.md). Existing ref-related lint warnings and the unchanged failed gene-quality gate remain recorded limitations.

Biological coverage remains 501 variants and 2,344 population observations, supplement manifest `698979885e03734a2cb32cf0eab95df0daadc50099600412e2c80c6414e95bd2`. Seven targeted source failures remain unresolved. The later retry capture recovered none and was not switched into the preview.

As with the original checkpoint, credentials, local `.tools/` captures and deployment state, retained datasets/models, dependencies, build caches and unrelated seminar artifacts remain local. Reports and pins are included; cache-dependent checks require their retained inputs. Uploading this checkpoint does not certify clean-clone reproducibility, full CI acceptance, model validity or release readiness. Further testing performed after this checkpoint is tracked separately until another explicit checkpoint update.
