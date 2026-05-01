#!/bin/bash
set -euo pipefail

DEBIAN_FRONTEND=noninteractive
export DEBIAN_FRONTEND

pushdq() {
	pushd "$@" >/dev/null
}

popdq() {
	popd >/dev/null
}

if [ "$(id -u)" != "0" ]; then
	echo "Re-run with sudo" 1>&2
	exit 1
fi

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

pushdq "$BASE_DIR"

STAGE_LIST=${STAGE_LIST:-${BASE_DIR}/stages/*}

echo "Running stages..."

for STAGE_DIR in $STAGE_LIST; do
	STAGE_DIR=$(realpath "${STAGE_DIR}")
	STAGE_NAME=$(basename "${STAGE_DIR}")

	echo "----------------------------"
	echo "- ${STAGE_NAME}"
	echo "----------------------------"

	pushdq "$STAGE_DIR"

	if [ -e skip ]; then
		echo "skipping"
		continue
	fi

	if [ -x run.sh ]; then
		./run.sh
	else
		echo "no run.sh?"
	fi

	popdq
done

popdq

echo "Done!"
