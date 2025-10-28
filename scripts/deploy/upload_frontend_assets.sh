#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(git rev-parse --show-toplevel)
FRONTEND_BUILD_DIR=${FRONTEND_BUILD_DIR:-"$ROOT_DIR/frontend/dist"}
ASSET_BUCKET=${ASSET_BUCKET:-}
FRONTEND_ASSET_VERSION=${FRONTEND_ASSET_VERSION:-${GITHUB_SHA:-latest}}
CACHE_CONTROL_MAX_AGE=${CACHE_CONTROL_MAX_AGE:-31536000}

if [[ -z "$ASSET_BUCKET" ]]; then
  echo "[upload_frontend_assets] ASSET_BUCKET must be provided" >&2
  exit 1
fi

if [[ ! -d "$FRONTEND_BUILD_DIR" ]]; then
  cat <<MSG >&2
[upload_frontend_assets] Build directory "$FRONTEND_BUILD_DIR" does not exist.
Ensure your frontend build pipeline populates this path before upload.
MSG
  exit 1
fi

if ! command -v aws >/dev/null 2>&1; then
  echo "[upload_frontend_assets] AWS CLI is required for asset uploads" >&2
  exit 1
fi

if ! command -v jq >/dev/null 2>&1; then
  echo "[upload_frontend_assets] jq is required to augment deployment metadata" >&2
  exit 1
fi

PREFLIGHT_MANIFEST="${DEPLOYMENT_METADATA_PATH:-deployment-metadata.json}"
TEMP_MANIFEST=$(mktemp)

aws s3 sync "$FRONTEND_BUILD_DIR" "s3://${ASSET_BUCKET}/${FRONTEND_ASSET_VERSION}/" \
  --delete \
  --cache-control "public, max-age=${CACHE_CONTROL_MAX_AGE}" \
  --metadata "deployed-at=$(date -u +%Y-%m-%dT%H:%M:%SZ)"

echo "[upload_frontend_assets] Uploaded assets to s3://${ASSET_BUCKET}/${FRONTEND_ASSET_VERSION}/" >&2

if [[ -f "$PREFLIGHT_MANIFEST" ]]; then
  jq \
    --arg assets "s3://${ASSET_BUCKET}/${FRONTEND_ASSET_VERSION}/" \
    '.frontend_assets = $assets' "$PREFLIGHT_MANIFEST" >"$TEMP_MANIFEST"
  mv "$TEMP_MANIFEST" "$PREFLIGHT_MANIFEST"
  echo "[upload_frontend_assets] Annotated deployment metadata with frontend asset location" >&2
else
  cat <<JSON >"$PREFLIGHT_MANIFEST"
{
  "frontend_assets": "s3://${ASSET_BUCKET}/${FRONTEND_ASSET_VERSION}/",
  "generated_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON
  echo "[upload_frontend_assets] Created deployment metadata at ${PREFLIGHT_MANIFEST}" >&2
fi
