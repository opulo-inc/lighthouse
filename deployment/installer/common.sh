#!/bin/bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

check_is_root() {
	if [ "$(id -u)" != "0" ]; then
		echo "Re-run with sudo" 1>&2
		exit 1
	fi
}

pushdq() {
	pushd "$@" >/dev/null
}

popdq() {
	popd >/dev/null
}

MAIN_USER_ID=1000
export MAIN_USER_ID
MAIN_USER=$(id -u $MAIN_USER_ID -n)
export MAIN_USER

MAIN_USER_HOME=$(getent passwd "$MAIN_USER" | cut -d: -f6)
export MAIN_USER_HOME

pido() {
	sudo -u $MAIN_USER CI=installer XDG_RUNTIME_DIR="/run/user/$MAIN_USER_ID" "$@"
}

systemctl-user() {
	pido systemctl --user "$@"
}
