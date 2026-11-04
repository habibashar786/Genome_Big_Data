# RSEM API/UI local release review

2026-10-22, Asia/Riyadh. Incremental review candidate after `4892e9b`; full-project acceptance remains open.

## Delivered behavior

`GET /api/v1/predict/models` describes each available model, exact SHA-256, unit and gene panel. The prediction page defaults to the existing research model and offers an explicit **Local multi-omic preview**. Switching models clears expression values. RSEM requires measurements for all 11 panel genes; blanks never become zeros. Units are neither converted nor substituted. Unknown genes, mixed/wrong units, negative/nonfinite values, missing measurements and stale model versions fail explicitly. The API does not train a replacement model on a serving request.

The preview reads the accepted scheduler artifact from baseline 4892e9b through a separate read-only Compose mount. Model, metadata, evaluation and explanation-background hashes must match the manifest. No artifact is copied over the existing served model. Both remain research-only; API responses and rendered results retain model identity, unit and submitted inputs. SHAP and LIME use the selected background. Results link to `/evaluation?model=local_multiomic`, which displays that artifact's OOF evidence rather than the existing model's metrics.

Legacy TPM requests retain partial-input compatibility and their previous probability, with omitted zero-default genes explicitly reported. The UI exposes the entire selected panel. Synthetic inputs used for engineering acceptance do not establish scientific suitability, cross-study normalization compatibility or clinical validity. Users must supply the same batch-normalized RSEM measurement profile as training; generic RSEM values, TPM and z-scores are not interchangeable.

## Verified results

| Acceptance | Result |
| --- | --- |
| Python/Spark suite in pipeline Compose runtime | 129 passed (includes 14 new serving-contract tests) |
| Original DAG structure in isolated Airflow runtime | 10 passed; no new schedule triggered |
| Frontend suite | 36 passed, including RSEM blank/selection/submission and contract-outage checks |
| Frontend lint / focused Ruff / API pip check | Passed |
| Real HTTP RSEM checks through nginx proxy | 14 passed |
| Existing platform serving checks | 9 passed; seven connections healthy |
| Accepted preview SHA-256 | `6fcf74933dbd3a7f1859b055ebc34b0ab9e29054bc2faee2f78daec09f4f0488` |
| Preview OOF ROC-AUC | 0.7084646394368501; 1,742 subjects, 24 features |
| Synthetic 11-gene input (123.5 each, age62, panel count5, TP53 mutation) | 0.5618 DECEASED-label probability; SHAP and LIME available |
| Existing TPM smoke probability | 0.36, unchanged; eight omitted expression genes reported |

In-app browser verification at a narrow 472px viewport confirmed cleared RSEM inputs, blank-panel rejection, real prediction, submitted input snapshot, SHAP/LIME tabs, model/version labels and matching evaluation navigation. Browser review caught and fixed the evaluation link contrast and text encoding. A synthetic-input screenshot is retained. Frontend accessibility checks cover structural WCAG rules; they do not replace native screen-reader or second-browser acceptance. No second browser is exposed by the connected browser inventory.

The full suite retains one SQLAlchemy deprecation warning; Airflow tests retain upstream deprecation warnings; jsdom emits its existing optional canvas warning. Initial sandbox-only host commands could not complete/socket access was denied; authoritative Python acceptance ran in Compose and HTTP/frontend checks were rerun successfully with local process/network access. The known repository-wide import-order finding in `api/routers/evidence.py` is still outside this change.

## Local operation

```powershell
docker compose -f docker-compose.yml -f compose.rsem.yml build api frontend
docker compose -f docker-compose.yml -f compose.rsem.yml up -d --no-deps --no-build --wait api frontend
.venv-win/Scripts/python.exe scripts/rsem_serving_acceptance.py
```

Open http://localhost:3000/predict and choose Local multi-omic preview. The override deliberately fails if the accepted artifact directory is missing. It is specific to this retained local baseline; rebuilding on a new host requires regenerating or restoring hash-verified artifacts, not merely cloning Git. To remove the preview configuration, recreate the API with the base Compose file and `--force-recreate`; the default model remains available. No cloud deployment, push, merge, retraining or promotion occurred.

## Remaining acceptance gaps

1. Independent scientific review: source/release and per-gene callability reconciliation, cross-study normalization/case-mix confounding, locked held-out study evaluation and time-to-event scope. The classifier is observed-outcome classification, not clinical survival prediction.
2. Update: [daily Airflow/MLflow acceptance](daily_mlflow_review.md) now verifies required live tracking and an enabled daily cached-source DAG with retry recovery. Fresh-source acquisition, multi-day soak, broader outage drills and alert delivery remain open. Earlier @once DAGs remain paused.
3. Longer soak/capacity, coordinated volume/database/artifact recovery, Kafka crash/offset recovery and a new-host rebuild.
4. Second browser, native screen reader, broader independent UI acceptance and repository-wide import-order cleanup.
5. Remaining L04–L14 / V2 research and product scope. Cheapest-cloud selection and public deployment follow complete local scope acceptance.

Evidence: [validation summary](evidence/rsem_api_ui_20261022/validation_summary.json), [HTTP checks](evidence/rsem_api_ui_20261022/http_acceptance.json), [serving smoke](evidence/rsem_api_ui_20261022/serving_smoke.json). Exact image IDs are in the summary. The candidate commit and preserved-index receipt are recorded externally to avoid a self-referential commit hash.
