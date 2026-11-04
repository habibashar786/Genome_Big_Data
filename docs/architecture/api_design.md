# GenomeFlow — Phase 14: FastAPI Backend REST API Design

## Overview
Phase 14 builds a high-performance, asynchronous **FastAPI REST API** serving genomic data, clinical variant search, GTEx tissue expression metrics, materialized Gold star-schema analytics views, and real-time ML outcome inference.

---

## Non-Negotiable Framing Rule
> **IMPORTANT:** In strict accordance with Phase 0 rules, all API endpoints and prediction responses explicitly state that outputs represent **statistical correlation within public/synthetic genomic datasets**, NOT clinical diagnosis or biological causation.

---

## API Architecture

```mermaid
flowchart TD
    subgraph Client Applications
        FE[React / Next.js Dashboard]
        EXT[Third-Party REST Clients]
    end

    subgraph FastAPI Backend (api/main.py)
        R1[Health Router: /health, /version]
        R2[Analytics Router: /api/v1/analytics/views]
        R3[Variants Router: /api/v1/variants/search]
        R4[Expression Router: /api/v1/expression/tissue]
        R5[Inference Router: /api/v1/predict/survival]
    end

    subgraph Data Lake & Models
        DL1[Gold Star Schema Parquet]
        DL2[Gold Analytics Views Parquet]
        M1[Trained ML Pipeline: survival_classifier.joblib]
    end

    FE & EXT --> R1 & R2 & R3 & R4 & R5
    R2 & R3 & R4 --> DL1 & DL2
    R5 --> M1
```

---

## Endpoint Contract Summary

| Method | Endpoint | Description | Request Query / Body | Response Schema |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Server status & uptime timestamp | None | `HealthResponse` |
| `GET` | `/api/v1/analytics/views` | List all 8 materialized Gold analytics views | None | `AnalyticsViewsListResponse` |
| `GET` | `/api/v1/analytics/views/{name}` | Retrieve paginated rows for an analytical view | `limit`, `offset` | `AnalyticsViewDataResponse` |
| `GET` | `/api/v1/variants/search` | ClinVar variant search by gene/significance | `gene`, `significance`, `limit` | `VariantSearchResponse` |
| `GET` | `/api/v1/expression/tissue` | GTEx tissue gene expression lookup | `tissue`, `gene`, `limit` | `TissueExpressionResponse` |
| `POST` | `/api/v1/predict/survival` | Real-time ML survival outcome inference | `SurvivalPredictionRequest` JSON | `SurvivalPredictionResponse` |

---

## Example ML Inference Payload

### Request (`POST /api/v1/predict/survival`)
```json
{
  "age_at_diagnosis": 64.0,
  "mutation_count": 5,
  "somatic_mutations": ["TP53", "BRCA1"],
  "gene_expression_tpm": {
    "TP53": 12.5,
    "BRCA1": 45.0
  }
}
```

### Response (`200 OK`)
```json
{
  "predicted_status": "DECEASED",
  "survival_probability": 0.742,
  "risk_score": 0.742,
  "top_feature_attributions": [
    {"feature": "age_at_diagnosis", "shap_val": 0.1842},
    {"feature": "mut_TP53", "shap_val": 0.1105},
    {"feature": "expr_BRCA1", "shap_val": -0.0512}
  ],
  "disclaimer": "GenomeFlow predictions reflect statistical correlation within public/synthetic genomic datasets. They MUST NOT be interpreted as clinical diagnosis or biological causation."
}
```

---

## OpenAPI Swagger & ReDoc Documentation
Interactive API documentation is automatically generated and accessible at:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
