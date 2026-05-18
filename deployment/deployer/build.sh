#!/bin/bash

# This script is used to build the deployer, it's not included in the final archive.

set -euo pipefail

DIST_DIR=$(pwd)/dist

if [[ -z "${MISE_TASK_NAME:-}" ]]; then
	echo "This script is meant to be run with 'mise run build', not directly."
	exit 1
fi

if [[ -d $DIST_DIR ]]; then
	echo "Removing existing dist directory..."
	rm -rf "$DIST_DIR"
fi

mkdir -p "$DIST_DIR"

IS_DIRTY=0
ARCHIVE_REV="HEAD"
SHORT_REV="$(git rev-parse --short "${ARCHIVE_REV}")"

if [[ -n "$(git status --porcelain)" ]]; then
	echo "WARNING: There are uncommitted changes. These **will** be stashed and included and the archive will be marked dirty."
	IS_DIRTY=1
	ARCHIVE_REV="$(git stash create)"
	SHORT_REV="${SHORT_REV}+$(git rev-parse --short "${ARCHIVE_REV}")"
fi

ARCHIVE_NAME="glimmer-deploy-${SHORT_REV}${IS_DIRTY:+-dirty}.tar.gz"

echo "Creating source archive..."

pushd .. >/dev/null

git archive --format=tar.gz --prefix glimmer/ -o "$DIST_DIR/glimmer.tar.gz" "${ARCHIVE_REV}"

popd >/dev/null

echo "Created source archive"

echo "Creating deploy archive..."
cp deployer/deploy.sh "$DIST_DIR"
cp deployer/README.md "$DIST_DIR"

tar -czf "${ARCHIVE_NAME}" -C "$DIST_DIR" .
echo "Created deployer archive"

echo "Cleaning up..."

rm -rf "$DIST_DIR"

echo "Finished. Deploy archive created at ./${ARCHIVE_NAME}"
