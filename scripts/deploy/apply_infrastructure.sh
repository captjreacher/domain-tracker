#!/usr/bin/env bash
set -euo pipefail

ENVIRONMENT=${1:-}
if [[ -z "$ENVIRONMENT" ]]; then
  echo "Usage: $0 <environment>" >&2
  exit 1
fi

WORKING_DIR=${TERRAFORM_WORKING_DIR:-infra/terraform}

if [[ ! -d "$WORKING_DIR" ]]; then
  cat <<MSG >&2
[apply_infrastructure] Terraform directory "$WORKING_DIR" not found.
Provide TERRAFORM_WORKING_DIR or ensure the IaC configuration is checked in.
MSG
  exit 1
fi

pushd "$WORKING_DIR" >/dev/null

echo "[apply_infrastructure] Initialising Terraform backend" >&2
terraform init -input=false

if terraform workspace list >/dev/null 2>&1; then
  if terraform workspace select "$ENVIRONMENT" >/dev/null 2>&1; then
    echo "[apply_infrastructure] Using existing workspace $ENVIRONMENT" >&2
  else
    echo "[apply_infrastructure] Creating workspace $ENVIRONMENT" >&2
    terraform workspace new "$ENVIRONMENT"
  fi
fi

echo "[apply_infrastructure] Applying Terraform for $ENVIRONMENT" >&2
terraform apply -auto-approve -input=false

popd >/dev/null
