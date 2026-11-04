# Phase 21 — Security design and verification

## Security boundary

The Docker Compose environment is a local development/demo deployment. All
browser-facing ports bind to `127.0.0.1`; PostgreSQL is reachable only on the
private Compose network. Public or cloud deployment requires TLS termination,
managed secrets, identity-aware access control, and a production network policy.

## Controls delivered

- FastAPI uses an explicit origin allow-list, disables credentialed wildcard
  CORS, validates trusted hosts, rejects unsafe request IDs, and emits CSP,
  clickjacking, MIME-sniffing, referrer, permissions, and cache headers.
- nginx applies matching browser security headers and suppresses version data.
- Airflow 3.3.2 uses FAB authentication, hides configuration, stores its API
  signing key and Fernet key in environment-driven settings, and runs a
  dedicated DAG processor. Example DAGs are disabled.
- MLflow 3.17.1 uses its current host/CORS middleware and is exposed only on
  localhost. PostgreSQL is not published to the host.
- Application, frontend, MLflow, Prometheus, Alertmanager, and Grafana
  containers use `no-new-privileges`; Grafana anonymous access is disabled.
- `.env.example` contains placeholders. Real secrets must be supplied outside
  version control; local fallbacks exist only to keep the demo bootable.
- CI blocks medium/high Bandit findings, high npm vulnerabilities, vulnerable
  Python packages, high/critical Trivy vulnerability/secret/misconfiguration
  findings, and unsafe pull-request dependency changes.

## Verification evidence (2026-10-15)

- Bandit: 0 medium/high findings (7 reviewed low findings).
- Ruff: all selected Python modules and tests passed.
- npm audit: 0 vulnerabilities.
- API security tests: 20 passed, including headers, CORS, and request-ID input.
- Docker: API, frontend, Airflow 3.3.2, MLflow 3.17.1, Kafka, PostgreSQL and the
  observability services healthy; both Airflow DAGs parsed with zero errors.

## Production deployment gates

Before exposing GenomeFlow beyond localhost: replace all fallback credentials,
use a secret manager and rotation policy, terminate TLS, authenticate MLflow,
put the API behind an identity-aware gateway/rate limiter, enable persistent
rate-limit storage for Airflow, restrict container egress, scan built images,
enable centralized audit retention, and run an independent penetration test.
