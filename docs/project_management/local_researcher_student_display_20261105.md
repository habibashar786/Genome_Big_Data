# Local researcher and student evaluation — 2026-11-05

Open http://127.0.0.1:5184/results and start with **Try the platform**. All feature links are collected under **Explore the platform**; filter implemented routes separately from planned integrations. The local UI/API review deployment is running. This is a usability evaluation candidate, not full-platform or scientific acceptance.

## Suggested review

| Workflow | What to check | Your outcome and notes |
| --- | --- | --- |
| Discover and About | Explain the project purpose and scope | Not tested by reviewer |
| Data Atlas | Inspect dataset provenance, coverage and lineage | Not tested by reviewer |
| Variant Explorer | Search AGL and compare phenotype/source context | Not tested by reviewer |
| Evidence graph 4826 | Five population observations; source timestamps and hashes | Not tested by reviewer |
| Evidence graph 47006 | Separate population rows; no invented common frequency | Not tested by reviewer |
| Evidence graph 48788 | Unavailable source and missing frequency remain visible | Not tested by reviewer |
| JSON download | Match variant ID, observations, source URLs and pins to UI | Not tested by reviewer |
| Expression | Check units, source dataset and available/missing data states | Not tested by reviewer |
| Knowledge | Trace evidence to its source and identify limitations | Not tested by reviewer |
| Prediction and evaluation | Confirm model availability; unavailable is not a substitute score | Not tested by reviewer |
| Pipeline and operations | Distinguish API availability from supporting services | Not tested by reviewer |
| Targets, findings, literature, models, operations workspaces | Distinguish existing tool links from planned integration | Not tested by reviewer |
| Accessibility | Tab/Enter/Space, visible focus, narrow window and reduced motion | Not tested by reviewer |
| API documentation | Inspect endpoint schemas and read-only calls | Not tested by reviewer |

For student exercises, describe one source-reported relationship and one gap. For research evaluation, retain the question, variant ID, query/filter, release, downloaded JSON and discrepancy notes. Record each outcome as pass, fail, unavailable or not tested. Independent scientific decisions remain separate.

## Current verification and limitations

The readiness page now includes a guided walkthrough and links to every application route, including the evidence graph and existing model/operations tools. Readiness-page tests: two passed. Frontend build: passed before the final guide-link styling adjustment; the styling was inspected in the running browser. Seventeen route/static-assessment HTTP checks responded; this confirms route reachability, not complete functional acceptance. API health, platform status, AGL variant search, graph 4826 and documentation returned HTTP 200. Documentation and OpenAPI JSON are proxied through the review frontend. The new guide was verified in the real browser, including keyboard focus. Temporary viewport override was reset.

Docker's Linux engine is not running. Current review-API connectivity reports 1/7 services (API) healthy, with Airflow, MLflow, Prometheus, Grafana, PostgreSQL and Kafka unavailable from this process. These checks use configured container hostnames; they do not independently prove every host service is stopped. No full service-stack deployment was claimed or activated. Model and analytics paths in the review API intentionally remain unconfigured.

The preview retains the last verified 501-variant supplement with 2,344 population observations. Seven targeted source failures remain unresolved. Scientific approval, runtime activation, model promotion, independent accessibility acceptance and the existing failing gene-quality gate remain pending. Unifying target workspaces, persistent investigations, publication intelligence, chemistry and generative research remain planned scope.

Evidence: `.tools/local-display-routes-20261105.json`, `.tools/researcher-platform-status-20261105.json`, and `evidence/local_display_20261105/testing-guide.png`. These changes remain local after the earlier GitHub checkpoint.
