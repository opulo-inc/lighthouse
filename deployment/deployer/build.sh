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

echo "Gathering build info..."

REPO_ROOT=$(git rev-parse --show-toplevel)
ARCHIVE_REV="HEAD"
SHORT_REV="$(git rev-parse --short "${ARCHIVE_REV}")"
ARCHIVE_NAME="glimmer-deploy-${SHORT_REV}.tar.gz"

# HACK: This copies the buildinfo script to the dist directory so that it can be run as a plain python
# script instead of requiring a full venv setup. We can't run it in-tree because the other files in `common`
# conflict with Python's stdlib.
BUILD_INFO_SCRIPT_SRC="$REPO_ROOT/host/src/glimmer/common/build_info.py"
BUILD_INFO_SCRIPT="$DIST_DIR/build_info.py"
cp "$BUILD_INFO_SCRIPT_SRC" "$BUILD_INFO_SCRIPT"

BUILD_INFO_NAME="$DIST_DIR/build_info.json"
python3 "$BUILD_INFO_SCRIPT" >"$BUILD_INFO_NAME"
rm "$BUILD_INFO_SCRIPT"

echo "Creating source archive..."

pushd .. >/dev/null

git archive --format=tar.gz --prefix glimmer/ -o "$DIST_DIR/glimmer.tar.gz" "${ARCHIVE_REV}" --add-file "$BUILD_INFO_NAME"

popd >/dev/null

echo "Created source archive"

echo "Creating deploy archive..."
rm "$BUILD_INFO_NAME"
cp deployer/deploy.sh "$DIST_DIR"
cp deployer/README.md "$DIST_DIR"

tar -czf "${ARCHIVE_NAME}" -C "$DIST_DIR" .
echo "Created deployer archive"

echo "Cleaning up..."

# rm -rf "$DIST_DIR"

echo "Finished. Deploy archive created at ./${ARCHIVE_NAME}"
