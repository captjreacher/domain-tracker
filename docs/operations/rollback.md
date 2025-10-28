# Rollback Playbook

This guide documents the standard operating procedures for reversing a faulty deployment. The steps assume the deploy pipeline defined in `.github/workflows/deploy.yml` and the helper scripts in `scripts/deploy/`.

## 1. Infrastructure as Code state reversion

1. Identify the last known good Git commit from `docs/operations/deployment-changelog.md`.
2. Checkout the commit locally and inspect the Terraform configuration in `infra/terraform/`.
3. Run `terraform state pull` to capture the current remote state for auditing.
4. Execute `terraform workspace select <environment>` to target the environment that requires rollback.
5. Apply the prior configuration:
   ```bash
   terraform init
   terraform apply -auto-approve -input=false \
     -var="container_image=<previous_image>" \
     -var="frontend_asset_version=<previous_asset_version>"
   ```
6. Validate the infrastructure state (load balancer health checks, database migrations, etc.) before proceeding.

## 2. Container image pinning

1. Locate the Docker image reference from the changelog entry (for example `ghcr.io/org/domain-tracker-api:<tag>`).
2. Update the environment specific variable store (Terraform variable file, parameter store, or GitHub environment secret) to reference the prior image tag.
3. Re-run the production job manually via the GitHub Actions UI with `workflow_dispatch`, ensuring the `DOCKER_IMAGE_TAG` environment override points to the desired tag.
4. Monitor the deployment until the orchestration platform reports healthy containers with the pinned image.

## 3. Frontend asset invalidation

1. Use the asset location recorded in the changelog (e.g. `s3://bucket/version/`).
2. If using a CDN (CloudFront/Fastly), submit an invalidation request for the affected paths:
   ```bash
   aws cloudfront create-invalidation --distribution-id <id> --paths "/version/*"
   ```
3. If using direct S3 hosting, remove the problematic version folder or restore the previous version by copying the assets back into place:
   ```bash
   aws s3 sync s3://bucket/<previous_version>/ s3://bucket/<current_version>/ --delete
   ```
4. Validate that cached content is refreshed by loading the application in a private browsing session.

## 4. Post-rollback actions

- Update `docs/operations/deployment-changelog.md` manually to record the rollback event.
- Create an incident report summarising root cause, mitigation steps, and follow-up actions.
- Schedule a pipeline change to automate the detection that triggered the rollback where possible.
