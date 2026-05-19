#!/bin/bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
DEPLOYMENT_DIR=$(pwd)
export DEPLOYMENT_DIR

source ./common.sh

check_is_root

if [[ -z "${STAGE_LIST:-}" || "${STAGE_LIST}" == "all" ]]; then
	STAGE_LIST=$(ls "${DEPLOYMENT_DIR}/stages")
fi

echo "Running stages:" "${STAGE_LIST//[[:space:]]/, }"

for STAGE_NAME in $STAGE_LIST; do
	export STAGE_NAME

	STAGE_DIR=$(realpath "stages/${STAGE_NAME}")
	export STAGE_DIR

	echo "----------------------------"
	echo "- ${STAGE_NAME}"
	echo "----------------------------"

	pushdq "$STAGE_DIR"

	if [ -e skip ]; then
		echo "skipping"
	elif [ -x run.sh ]; then
		./run.sh
	else
		echo "no run.sh?"
	fi

	popdq
done

echo "Done!"
