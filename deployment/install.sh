#!/bin/bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
DEPLOYMENT_DIR=$(pwd)
export DEPLOYMENT_DIR

source ./common.sh

check_is_root

STAGE_LIST=${STAGE_LIST:-${DEPLOYMENT_DIR}/stages/*}

echo "Running stages..."

for STAGE_DIR in $STAGE_LIST; do
	STAGE_DIR=$(realpath "${STAGE_DIR}")
	export STAGE_DIR

	STAGE_NAME=$(basename "${STAGE_DIR}")
	export STAGE_NAME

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

echo "Done!"
