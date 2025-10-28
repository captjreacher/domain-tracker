#!/usr/bin/env bash
set -euo pipefail

CHANGELOG_PATH=${CHANGELOG_PATH:-docs/operations/deployment-changelog.md}
DEPLOYMENT_ENV=${DEPLOYMENT_ENV:-}
DOCKER_REGISTRY=${DOCKER_REGISTRY:-}
DOCKER_IMAGE_NAME=${DOCKER_IMAGE_NAME:-}
DOCKER_IMAGE_TAG=${DOCKER_IMAGE_TAG:-}
FRONTEND_ASSET_VERSION=${FRONTEND_ASSET_VERSION:-}
PUSH_CHANGELOG=${PUSH_CHANGELOG:-false}
GIT_BRANCH=${GITHUB_REF_NAME:-main}
GIT_COMMIT=${GITHUB_SHA:-$(git rev-parse --short HEAD)}
TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)

if [[ -z "$DEPLOYMENT_ENV" ]]; then
  echo "[record_artifact_version] DEPLOYMENT_ENV is required" >&2
  exit 1
fi

if [[ -z "$DOCKER_IMAGE_NAME" || -z "$DOCKER_IMAGE_TAG" ]]; then
  echo "[record_artifact_version] Docker image name and tag must be supplied" >&2
  exit 1
fi

mkdir -p "$(dirname "$CHANGELOG_PATH")"

if [[ ! -f "$CHANGELOG_PATH" ]]; then
  cat <<HEADER >"$CHANGELOG_PATH"
# Deployment Changelog

Records the immutable versions promoted through the delivery pipeline.
HEADER
fi

cat <<ENTRY >>"$CHANGELOG_PATH"
## ${TIMESTAMP} — ${DEPLOYMENT_ENV}
- Commit: ${GIT_COMMIT}
- API image: ${DOCKER_REGISTRY}/${DOCKER_IMAGE_NAME}:${DOCKER_IMAGE_TAG}
- Frontend assets: ${FRONTEND_ASSET_VERSION}
ENTRY

echo "[record_artifact_version] Appended deployment details to ${CHANGELOG_PATH}" >&2

if [[ "${PUSH_CHANGELOG,,}" == "true" ]]; then
  if [[ -z "${GITHUB_TOKEN:-}" ]]; then
    echo "[record_artifact_version] GITHUB_TOKEN is required to push changelog updates" >&2
    exit 1
  fi

  git config --global user.email "ci@users.noreply.github.com"
  git config --global user.name "domain-tracker CI"
  git add "$CHANGELOG_PATH"
  if git diff --cached --quiet; then
    echo "[record_artifact_version] No changelog updates to push" >&2
    exit 0
  fi

  git commit -m "chore: record ${DEPLOYMENT_ENV} deployment on ${TIMESTAMP} [skip ci]"
  git push "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "HEAD:${GIT_BRANCH}"
  echo "[record_artifact_version] Pushed changelog update to ${GIT_BRANCH}" >&2
fi
