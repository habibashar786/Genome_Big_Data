# GitHub research-review checkpoint — 2026-11-04

This checkpoint captures the implemented project source, tests, contracts, infrastructure definitions and retained review evidence. It is a work-in-progress research candidate. Scientific approval, runtime activation and full-project acceptance remain pending; no production deployment or merge is authorized by this checkpoint.

The latest biological review covers 501 variants, 2,303 population frequency observations and 2,942 pathway memberships. Fourteen previously affected variants recovered at least one source; 193 variants still have a source failure. Prior successful observations are preserved. See [the current review](biological_retry_review_20261104.md) for comparison, graph verification and separate acceptance gates.

Current snapshot manifest SHA-256: `6ab74178181a05afc2ec02d7fd5696fb0ade3c4c579720c031d8b7f30e117b58`. The prior 301-variant rollback manifest is `e2686298b9d84d095b15c903006deb680638e7d07d21bfeea2ed167e7c36d312`.

Local source caches, retained datasets/models, dependencies, credentials and generated build caches are excluded. In particular, `.tools/` contains the immutable biological captures and local review services; these are not uploaded. The committed reports retain their pins and source provenance. Local snapshot-dependent checks require those inputs and are not claimed to be reproducible from a clean clone alone. Large local soak logs and unrelated seminar artifacts remain local.

Validation is recorded by milestone. For the latest biological increment: 50 focused backend tests passed; local API parity, incorrect-pin rejection, disable/restore rollback and raw-response normalization passed; real-browser checks verified new and recovered variants before the preview switch. This checkpoint does not claim that a fresh full-repository test suite or GitHub Actions run has passed.

The checkpoint is pushed on a separate `codex/` branch. The active checkout and index are preserved. No schedule, model, serving dataset, scientific decision or policy threshold is activated by uploading this source snapshot.
