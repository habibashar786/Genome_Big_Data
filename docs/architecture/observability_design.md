# GenomeFlow — Observability Design

**Phase 20: Observability**

## Scope

The local API exposes structured request logs and Prometheus-compatible metrics.
Docker Compose now supplies Prometheus collection, a provisioned Grafana
dashboard, executable alert rules, and an Alertmanager UI. API metrics remain
process-local and reset when the API restarts; Prometheus persists its scraped
time series in a named volume.

```mermaid
flowchart LR
    CLIENT["Dashboard / API client"] --> API["FastAPI"]
    API --> LOGS["JSON request logs"]
    API --> METRICS["/metrics endpoint"]
    LOGS --> COLLECTOR["CloudWatch / log collector"]
    METRICS --> PROM["Prometheus-compatible scraper"]
    PROM --> DASH["Operational dashboard"]
    COLLECTOR --> ALERT["Alert route"]
    DASH --> ALERT
```

## Local operations stack

| Component | URL | Version-controlled configuration |
|---|---|---|
| API metrics | `http://localhost:8000/metrics` | `api/observability.py` |
| Prometheus | `http://localhost:9090` | `infrastructure/observability/prometheus.yml` |
| Alertmanager | `http://localhost:9093` | `infrastructure/observability/alertmanager.yml` |
| Grafana | `http://localhost:3001` | `infrastructure/observability/grafana/` |

Start the platform with `docker compose up --build -d`. Open Grafana and select
the provisioned **GenomeFlow API Operations** dashboard. Generate traffic via
the frontend or `/docs`, then confirm the API target is up, request rates are
visible, and average latency is populated.

The repository's Grafana password fallback is for local development only. Set
`GRAFANA_ADMIN_USER` and `GRAFANA_ADMIN_PASSWORD` in the untracked `.env` file.
Phase 21 must remove insecure service defaults before any shared deployment.

## Signals

| Signal | Source | Purpose |
|---|---|---|
| Request count | `genomeflow_http_requests_total` | Traffic and response-code rate |
| Request duration total | `genomeflow_http_request_duration_seconds_total` | Latency trend when paired with request counts |
| Correlation ID | `X-Request-ID` header and JSON log field | Trace a browser/API request through logs |
| Pipeline task state | Airflow task logs and UI | Batch failures and retries |
| Streaming lag / DLQ events | Kafka broker and consumer metrics | Detect delayed ClinVar processing and invalid events |
| Data quality gate outcome | Existing DQ report artifacts and Airflow task state | Detect broken reference-build or quality thresholds |

## Alert policy for a deployed environment

- Page or ticket on sustained API 5xx responses, not a single failed request.
- Alert on sustained latency degradation after a workload-specific baseline has
  been measured; this project does not invent a latency SLO.
- Alert on failed Airflow DAG runs, Kafka DLQ growth, or data-quality-gate
  failures immediately because these block data freshness or correctness.
- Route alerts with the request ID, DAG/task identifier, service name, and
  deployment version so responders can locate evidence quickly.

The local rules implement API-down, sustained 5xx-ratio, and sustained average
latency alerts. Alertmanager deliberately has no external notification receiver
in source control; alerts appear in its UI. A real notification route requires
an approved destination and deployment-managed secret, so it is a deployment
acceptance item rather than a repository credential.

## Security and privacy

Request logs record method, route template, status, duration, and request ID.
They do not log query parameters, request bodies, model inputs, credentials, or
genomic values. Keep this rule when adding logs to data and ML jobs.

## Verification

`tests/test_api.py` verifies request IDs, metric rendering, and failure-path
logging. `docker compose config --quiet` validates service wiring. Completion
also requires a Docker runtime smoke test proving that Prometheus scrapes the
API, Grafana provisions the dashboard, and Alertmanager loads the rules.

This design is not a claim that a cloud collector, external pager, or production
SLO has been deployed. The two-second latency rule is explicitly a demo
threshold until a representative deployed workload establishes a baseline.

## Runtime acceptance record

On 2026-10-15, the complete Docker Compose stack was built and started locally.
The API, frontend, Airflow webserver and scheduler, Kafka, PostgreSQL, MLflow,
Prometheus, Alertmanager, and Grafana were operational. HTTP checks for all
published services returned 200. Prometheus reported the `genomeflow-api`
target as `up`; all three alert rules reported healthy; and Grafana provisioned
the `GenomeFlow API Operations` dashboard with three panels.

The smoke test also found and corrected three integration defects: missing API
image source packages, a missing MLflow PostgreSQL driver, and container health
checks that did not match the installed Kafka path or nginx listener address.
