# V2.0 baseline-lock evidence packet

Gate status: **approved for local V2.1 development**  
Evidence ID: `V2.0-2026-10-17-01`  
Captured: 2026-10-17  
Git baseline: `acae2405a31a58c83dd87b3ec62eade54655b2c9` on `main`

## Executive result

The new Discover slice meets its measured frontend accessibility, performance,
responsive-layout, evidence-labelling and security thresholds. The platform is
healthy at 7/7 services, and Airflow DAG integrity passed in the Linux
container. The Java-dependent Spark subset now passes using portable Temurin
Java 17. V2.1 must not start until this packet receives independent approval.

## Acceptance matrix

| Control | Result | Evidence |
|---|---|---|
| Automated accessibility | Pass | axe-core WCAG A/AA scan; Lighthouse accessibility 100 |
| Keyboard-only search | Pass | Automated Tab → type BRCA1 → Tab → Enter → `/variants?gene=BRCA1` test |
| Production performance | Pass | Lighthouse performance 97; LCP 2,424 ms; TBT 84 ms; CLS 0 |
| Best practices | Pass | Lighthouse 100 |
| Responsive layout | Pass | Desktop 1440 x 1000 and true mobile 390 x 844 captures; mobile horizontal overflow 0 |
| Live status integrity | Pass | Sidebar resolves `/health` and `/api/v1/platform/status`; 7/7 services and API v1.0.0 observed |
| Fixed sidebar claims removed | Pass | No fixed test count, health claim or frontend version remains in the sidebar |
| Prediction failure semantics | Pass | Failure reports `live_api_unavailable`; no fallback score is generated |
| Frontend tests | Pass | 5/5 Vitest tests |
| Frontend lint/build | Pass | Oxlint clean; Vite production build successful |
| API tests | Pass | 21/21 focused API tests |
| Applicable Python suite | Pass | 95 non-Spark tests passed; five Spark tests passed separately under Java 17 |
| Spark verification | Pass | ClinVar analytics 3/3; GTEx melt 2/2 using Temurin 17.0.20.1 and the project Python environment |
| Airflow DAG integrity | Pass in Linux container | Two DAGs parsed, zero import errors; batch 16 tasks and streaming 1 task |
| Frontend dependency security | Pass | npm audit: 0 vulnerabilities |
| Python static security | Pass | Bandit: 0 medium/high findings after HTTP(S) allow-list control |
| OpenAPI snapshot | Pass | Snapshot stored and SHA-256 recorded |
| Runtime health | Pass | API, Airflow, MLflow, Prometheus, Grafana, Postgres and Kafka healthy |
| Rollback mechanism | Ready | Set `VITE_V2_UI_ENABLED=false`; Docker UI on port 3000 remains unchanged |
| Independent evidence review | Pass | Hashes, thresholds, test outcomes, failure disclosures and rollback scope rechecked on 2026-10-18 |

## Performance evidence

The first development-server run was rejected because an external Google Fonts
request stalled in the restricted environment. The font request was removed and
replaced with system font stacks. The accepted production-build result is:

| Metric | Result | Gate |
|---|---:|---:|
| Performance | 97 | >=90 |
| Accessibility | 100 | 100 automated target |
| Best practices | 100 | >=95 |
| Largest Contentful Paint | 2,424 ms | <=2,500 ms |
| Total Blocking Time | 84 ms | <=200 ms |
| Cumulative Layout Shift | 0 | <=0.1 |

## Evidence artifacts

All artifacts are under `docs/project_management/evidence/v2-ui-002/`.

| Artifact | SHA-256 |
|---|---|
| `discover-desktop-1440x1000.png` | `C1EC75396EF16C838D5924D70284F5E7B8CDA27826793BFE79301D1CB93B0658` |
| `discover-mobile-390x844.png` | `A5AA8FFB49208A41E279A732B08AABEF3DE60ADF70E26FFC219810A4FF6DEEB2` |
| `lighthouse-production.json` | `2EAECFBB5983E56A77D2BE49E1F51C075E395F26F28AA413ABD2D451B7C72F44` |
| `openapi.json` | `2D69899245A70057FE38A781DEE7B42154BB558540300D7652E37B655A499D40` |

## Rollback reference

The repository was already dirty before V2 work, so the Git baseline alone is
not claimed as a clean complete-project restore point. Rollback is layered:

1. Set `VITE_V2_UI_ENABLED=false` and rebuild to restore the legacy Overview.
2. Keep the current Docker frontend on port 3000 until gate approval.
3. Use Git head `acae2405a31a58c83dd87b3ec62eade54655b2c9` as the pre-V2 code reference.
4. Revert only the V2 frontend files listed in `v2_ui_001_implementation_evidence.md`;
   do not reset unrelated user work.

## Remaining closure actions

No V2.0 closure action remains. External release approval is still required at
V2.6 and is not implied by this local development approval.

The Java runtime is a portable local test tool under `.tools/temurin17` and is
excluded from Git. Spark workers were explicitly bound to the project virtual
environment through `PYSPARK_PYTHON` and `PYSPARK_DRIVER_PYTHON`; no application
runtime contract changed.

The repository-wide Ruff scan also identified 27 pre-existing import-order
findings in files outside this V2 slice. The changed platform router passes its
focused Ruff check. Those baseline formatting findings are recorded for later
mechanical cleanup and are not rewritten as V2 regressions.

## Approval record

| Role | Reviewer | Decision | Date | Notes |
|---|---|---|---|---|
| Product/scientific | User | Approved to continue | 2026-10-18 | Approval recorded from the explicit continuation instruction |
| Evidence-only QA | Codex separate review pass | Approved for local V2.1 | 2026-10-18 | Rechecked artifact hashes, thresholds, tests, disclosed limitations and rollback scope; not external release approval |
