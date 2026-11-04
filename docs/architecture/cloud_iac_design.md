# GenomeFlow — Cloud Architecture & IaC Design

**Phase 19: Cloud Architecture & IaC**

> Status: design and Terraform validation complete; AWS resources have **not**
> been provisioned. This document describes the approved target architecture,
> not a deployed environment.

## 1. Objective

GenomeFlow's local Docker stack proves the application integration. The cloud
design separates durable data, managed state, batch compute, streaming, and
serving so each can scale independently without changing the public/synthetic
data-only scope.

```mermaid
flowchart LR
    SRC["Public sources: GTEx, ClinVar, cBioPortal, Ensembl"] --> MWAA["MWAA: orchestration"]
    MWAA --> S3B["S3 bronze"]
    S3B --> SPARK["EMR Serverless or AWS Glue: Spark ETL"]
    SPARK --> S3S["S3 silver"] --> S3G["S3 gold / ML artifacts"]
    CV["ClinVar release events"] --> MSK["Amazon MSK"] --> S3B
    S3G --> RDS["RDS PostgreSQL"]
    S3G --> ML["MLflow-compatible tracking and artifacts"]
    RDS --> ECS["ECS Fargate: FastAPI"]
    ML --> ECS
    ECS --> EDGE["Reviewed ALB + TLS edge"] --> FE["React frontend"]
    ECS --> CW["CloudWatch logs, metrics, alarms"]
    MWAA --> CW
    SPARK --> CW
```

## 2. Service decisions

| Concern | AWS target | Reason | Deliberate boundary |
|---|---|---|---|
| Lake zones | S3 | Durable, low-cost object storage maps directly to bronze/silver/gold Parquet layers | Buckets remain private and are not a data-sharing surface |
| Spark ETL | EMR Serverless or Glue | Managed Spark is appropriate for scale-demo and production-size transforms | Select one after workload and cost testing; neither is provisioned in the starter |
| Orchestration | MWAA | Managed Airflow aligns with the existing DAGs | Requires a dedicated networking, IAM, and cost review |
| Event stream | MSK | A managed evolution of the existing ClinVar Kafka workload | Not required for batch-only deployments |
| Metadata / serving | RDS PostgreSQL | Compatible with existing schema and MLflow metadata use | Private access only; no public RDS endpoint |
| API | ECS Fargate | Fits the current containerized FastAPI image with minimal operational load | An ALB, TLS certificate, task roles, and ECR images are prerequisites for a real service |
| Observability | CloudWatch | Native logs, metrics, and alarms across managed services | Formal SLOs and alarms belong to Phase 20 |

## 3. Security and data controls

- The project is restricted to public or synthetic genomic data. Protected,
  identifiable, or controlled-access human data is out of scope.
- S3 zones are versioned, encrypted at rest, and blocked from public access.
- RDS is encrypted, placed in private subnets, and uses an AWS-managed secret
  rather than a Terraform-stored password.
- Workload access should use least-privilege IAM roles scoped to required bucket
  prefixes, CloudWatch log groups, and Secrets Manager reads.
- Production serving requires TLS termination at a reviewed edge and no direct
  task or database exposure to the internet.
- Terraform state can contain resource metadata. Before team usage, migrate it
  from local state to an account-owned encrypted remote backend with locking.

## 4. Terraform layout

`infrastructure/terraform/` contains a deliberately small, validated starting
point rather than a claim of a production deployment.

| Module | Current responsibility | Not included yet |
|---|---|---|
| `network` | VPC and two private subnets | NAT gateways, public subnets, endpoints, route tables |
| `data_lake` | Versioned encrypted S3 zones with public access blocked | Lifecycle tiers and prefix-scoped IAM policies |
| `database` | Private encrypted PostgreSQL RDS contract and generated secret | ECS-to-RDS ingress rule and migration workflow |
| `serving` | ECS cluster, API task definition, and CloudWatch log group | IAM execution/task roles, ALB, TLS, ECS service, autoscaling |

The omitted elements are intentional: they require real account identifiers,
domain ownership, image registry references, and approved network controls.

## 5. Promotion path

1. Build and scan immutable backend and frontend images; publish them to an
   account-owned registry.
2. Create an environment-specific `tfvars` file from the committed example;
   use no long-lived AWS keys or plaintext database passwords.
3. Configure an encrypted remote Terraform state backend and CI identity.
4. Review `terraform plan` and service costs, then apply only to a development
   account.
5. Add scoped IAM roles, private service connectivity, an ALB, TLS, and health
   checks before exposing the API.
6. Add MWAA, Spark, and MSK only when their respective workload is activated.
7. Validate ingestion, data quality gates, and API behavior against public or
   synthetic data; record measured cost and performance instead of estimates.

## 6. Verification performed

The Terraform source was formatted and validated locally:

```text
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
```

Provider initialization selected the HashiCorp AWS provider but did not create,
modify, or inspect any AWS account resources. A `terraform plan` is intentionally
deferred until an approved AWS account, image URIs, and environment values exist.

## 7. Limits and next phase

No AWS deployment, cost figure, scale benchmark, or operational SLA is claimed
by this phase. Phase 20 should introduce application/ETL metrics, structured
logs, dashboards, alert rules, and a documented incident path before any
production-like rollout.
