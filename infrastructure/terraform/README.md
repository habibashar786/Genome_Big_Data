# GenomeFlow AWS foundation (Phase 19)

This directory is an AWS infrastructure design and Terraform foundation. It has not been applied to an AWS account; the repository must not claim a cloud deployment until an approved environment has actually been provisioned.

## What it models

- Versioned, encrypted S3 zones for bronze, silver, gold, artifacts, and logs.
- A VPC with private subnets across two availability zones.
- A private, encrypted PostgreSQL RDS instance for metadata and optional serving tables.
- ECS/Fargate task definition contract for the API.
- Explicit MSK, MWAA, and EMR/Glue extension points; they are not enabled by default.

## Safe workflow

```powershell
cd infrastructure/terraform
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -var-file=environment/dev.tfvars
```

Copy `environment/dev.tfvars.example` to `environment/dev.tfvars` before planning. Apply only after reviewing the plan and AWS costs. State is local until a reviewed remote backend is configured.
