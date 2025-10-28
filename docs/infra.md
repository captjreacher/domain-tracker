# Infrastructure Overview

This document outlines the infrastructure-as-code layout introduced under `infra/terraform/` and the variables that must be provided per environment.

## Terraform layout

The Terraform configuration lives in `infra/terraform/` and is split into:

- `providers.tf` – Declares the Terraform version constraint, required providers (AWS, Supabase, Random), and global provider configuration variables.
- `main.tf` – Models the Supabase project, AWS networking and compute for the Node.js API, and the static frontend delivery stack (S3 + CloudFront + Route53).

Remote state configuration should be defined per-environment using a `backend` block inside a `terraform {}` stanza (for example via `terraform.workspace.tfvars` or `backend.hcl` files that are not committed). We recommend storing state in an encrypted S3 bucket with DynamoDB table locking.

## Environments

Create one workspace per environment (`dev`, `staging`, `prod`). Supply the following variables for each workspace via `terraform.tfvars` files or environment variables:

| Variable | Description |
| --- | --- |
| `supabase_access_token` | Personal access token with permissions to manage Supabase organization resources. |
| `supabase_organization_id` | Supabase organization identifier that owns the project. |
| `supabase_region` | Region for the Supabase project (defaults to `us-east-1`). |
| `supabase_project_reference` | Short reference string for the project. |
| `supabase_allowed_email_domains` | List of allowed email domains for auth sign-ups (empty list enables all). |
| `supabase_storage_buckets` | Map describing additional Supabase storage buckets to provision. |
| `api_image` | Docker image URI (including tag) for the Node.js API container. |
| `api_cpu` / `api_memory` | Fargate task sizing for the API. |
| `frontend_domain` | Domain that should serve the static frontend. |
| `api_domain` | Domain that fronts the API load balancer. |
| `route53_zone_id` | Hosted zone ID where DNS records should be created. |
| `acm_certificate_arn` | ACM certificate ARN covering the frontend and API domains. |
| `aws_region` | AWS region where compute/networking resources are provisioned. |

For secrets, use `terraform apply` with environment variables (e.g. `TF_VAR_supabase_access_token`) or a secrets manager such as `direnv` + 1Password. Do not commit plaintext secret values.

## State management workflow

1. Authenticate with AWS (e.g. via `aws sso login`) and ensure the CLI profile matches the environment.
2. Export Supabase credentials for Terraform (e.g. `export TF_VAR_supabase_access_token=...`).
3. Select or create the Terraform workspace (`terraform workspace select dev || terraform workspace new dev`).
4. Initialize Terraform with the remote backend configuration (`terraform init -backend-config=env/dev.backend.hcl`).
5. Plan and apply changes (`terraform plan -var-file=env/dev.tfvars`, `terraform apply -var-file=env/dev.tfvars`).
6. After apply, propagate generated secrets (like the Supabase service role key) to application configuration management if required.

Keep remote state files encrypted and locked. Rotate Supabase and AWS credentials periodically and update `terraform.tfvars` files accordingly.
