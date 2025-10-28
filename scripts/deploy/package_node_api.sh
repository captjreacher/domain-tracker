#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(git rev-parse --show-toplevel)
API_SOURCE_DIR=${API_SOURCE_DIR:-"$ROOT_DIR/api"}
DOCKERFILE_PATH=${DOCKERFILE_PATH:-"$API_SOURCE_DIR/Dockerfile"}
OWNER=${GITHUB_REPOSITORY_OWNER:-${GITHUB_REPOSITORY%%/*}}
OWNER=${OWNER,,}
DOCKER_REGISTRY=${DOCKER_REGISTRY:-"ghcr.io/${OWNER:-domain-tracker}"}
DOCKER_IMAGE_NAME=${DOCKER_IMAGE_NAME:-domain-tracker-api}
DOCKER_IMAGE_TAG=${DOCKER_IMAGE_TAG:-${GITHUB_SHA:-latest}}
FULL_IMAGE_REF="${DOCKER_REGISTRY}/${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG}"
METADATA_PATH=${DEPLOYMENT_METADATA_PATH:-deployment-metadata.json}

if [[ ! -f "$DOCKERFILE_PATH" ]]; then
  cat <<MSG >&2
[package_node_api] Unable to locate a Dockerfile at "$DOCKERFILE_PATH".
Set DOCKERFILE_PATH or API_SOURCE_DIR to point at your Node API source code.
MSG
  exit 1
fi

echo "[package_node_api] Building ${FULL_IMAGE_REF} using ${DOCKERFILE_PATH}" >&2
docker build --pull --tag "$FULL_IMAGE_REF" -f "$DOCKERFILE_PATH" "$API_SOURCE_DIR"

if [[ "${SKIP_DOCKER_PUSH:-0}" != "1" ]]; then
  echo "[package_node_api] Pushing ${FULL_IMAGE_REF}" >&2
  docker push "$FULL_IMAGE_REF"
else
  echo "[package_node_api] SKIP_DOCKER_PUSH=1, skipping docker push" >&2
fi

cat <<JSON >"$METADATA_PATH"
{
  "api_image": "${FULL_IMAGE_REF}",
  "commit": "${GITHUB_SHA:-unknown}",
  "generated_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON

echo "[package_node_api] Wrote deployment metadata to ${METADATA_PATH}" >&2
