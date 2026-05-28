#!/bin/bash
set -euo pipefail
set -x

source ../../common.sh

if [[ ! -v FILEBROWSER_REINSTALL ]]; then
	if [[ -e ${MAIN_USER_HOME}/.local/bin/filebrowser ]]; then
		echo "filebrowser already installed, skipping. Set FILEBROWSER_REINSTALL to force reinstall."
		exit 0
	fi
fi

VERSION=${FILEBROWSER_VERSION:-"v1.3.3-stable"}
FBBIN=${MAIN_USER_HOME}/.local/bin/filebrowser
FBCFG=${MAIN_USER_HOME}/.config/filebrowser

pido mkdir -p "$(dirname "$FBBIN")"
pido mkdir -p "$FBCFG"

pido wget --quiet "https://github.com/gtsteffaniak/filebrowser/releases/download/$VERSION/linux-arm64-filebrowser" -O "$FBBIN"
pido chmod +x "$FBBIN"

pido install -m 655 -D -t "$FBCFG" files/config.yaml
pido install -m 655 -D -t "$FBCFG" files/custom.css

systemctl-user enable ./files/filebrowser-helper.service
systemctl-user enable ./files/filebrowser.service
