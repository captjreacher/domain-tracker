# Terraform Infrastructure

This directory hosts the Terraform configuration that provisions infrastructure for the Domain Tracker platform. The deployment pipeline expects to run `terraform init`, select a workspace named after the target environment (for example `staging` or `production`), and then execute `terraform apply` from this directory.

Populate this folder with your Terraform modules, backend configuration, and any required variable definitions. The pipeline injects `TF_VAR_container_image` and `TF_VAR_frontend_asset_version` so that the infrastructure layer can roll out new container revisions and asset identifiers.
