# Full local supporting stack review — 2026-11-05

Docker Desktop is running. The existing local PostgreSQL, Kafka, Airflow API, MLflow, Prometheus, Alertmanager and Grafana services are available. The current application API and frontend were rebuilt and deployed into Docker. This enables local evaluation, not scientific approval or runtime activation of pipelines/models.

## Open the project

- Main browser-tested Docker entry: http://127.0.0.1:3000/results. The built frontend is served by nginx and uses the Docker API.
- Alternate development entry: http://127.0.0.1:5184/results, using Vite with Docker API 8000. Initial port-3000 failures were traced to an nginx /results directory redirect to port 80. An exact SPA route fixed the redirect. All sixteen container routes and direct browser results-to-graph navigation passed afterward.
- API documentation: http://127.0.0.1:8000/docs; same-origin schema at `/openapi.json`.
- Airflow: http://localhost:8080 (schedules paused; scheduler and DAG processor stopped).
- MLflow: http://localhost:5000; Grafana: http://localhost:3001; Prometheus: http://localhost:9090; Alertmanager: http://localhost:9093.

Existing credentials are unchanged and are not reproduced in this handoff. Do not trigger DAGs or enable schedules as part of evaluation.

## Deployment and guards

The local override is `.tools/full-local-review-20261105/compose.json`, applied after `docker-compose.yml`. It pins the accepted context and 501-variant biological supplement, mounts matching Gold and Silver sources read-only from retained run `94f1d592a7787780`, and leaves model and analytics directories unconfigured. No replacement evidence, generated scores or fresh training was activated.

The scheduler and DAG processor auto-started when Docker started and were stopped before deployment work. All 15 stored DAG records across the main and acceptance Airflow databases were checked paused, then rechecked at handoff. Both scheduling processes remain exited. No DAG was manually triggered and no schedule was enabled. Newly created DAGs are configured paused in the local override. The standalone acceptance Airflow container remains stopped.

To reapply the UI/API deployment from the repository root while retaining the stopped schedulers:

```powershell
docker compose -f docker-compose.yml -f .tools/full-local-review-20261105/compose.json up -d --no-deps --no-build --wait api frontend
```

Do not run an unqualified `compose up` as the review startup command; it includes scheduler services. Docker experienced a restart during setup; deployment and all final checks were completed afterward. Existing volumes were preserved and no application/source-data migration or model promotion was performed.

## Verification

Final Docker API service connectivity: **7/7 healthy** (API, Airflow, MLflow, Prometheus, Grafana, PostgreSQL, Kafka). Alertmanager was also running. This is connectivity, not scientific/model acceptance or a new security audit. Sixteen container UI/schema routes returned HTTP 200; API health, source inventory, expression, variant search, graph, context export and OpenAPI schema responded.

Real-browser checks through the Docker-backed port-5184 interface:

- Results/readiness displays 7/7 services and pending approval labels.
- Data Atlas displays retained source provenance and honestly reports the missing RSEM collection.
- AGL variant search returns source evidence; Docker graph 4826 includes five phenotype nodes and five population observations.
- Graph 4826 population disclosure opens by keyboard. Browser-downloaded JSON was compared with the container API and matched exactly.
- Missing-source graph 48788 retains visible evidence gaps; no zero frequency was substituted.
- TP53 versus BRCA1 expression comparison renders tissue-aligned TPM data. API TP53 query reports 54 tissue records.
- Prediction reports unavailable model contracts; evaluation API returns an explicit missing-artifact 404. No substitute score or mock evaluation was supplied.

All 24 original source, serving and policy pins remain unchanged. Evidence is in `evidence/full_local_review_20261105/`, including browser workflow text, image identities, paused DAG records, graph checks and a screenshot. Builds succeeded. No new full-repository test-suite or full accessibility acceptance is claimed.

## Readiness limits

The project is available for bounded researcher/student usability evaluation. Model prediction/evaluation, post-gate analytics, scheduled execution, scientific approval and runtime activation remain pending. The pinned run lacks the sample-linked RSEM source collection. Seven targeted biological lookup failures remain unresolved; wider panel gaps remain labelled. Unified targets, persistent investigations, publication intelligence and other planned workspaces remain incomplete. The unchanged gene-reconciliation quality gate still fails. Supporting services being healthy does not close those gates.

The prior host-only review API remains available on port 8094 as the previous isolated service. The main port-5184 browser interface now uses Docker API 8000; the audit endpoint remains local on 8094. The container frontend uses API 8000 directly. Changes remain local after GitHub checkpoint `d7a165a`.
