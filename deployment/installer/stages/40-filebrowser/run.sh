#!/bin/bash
set -euo pipefail

source ../../common.sh

if [[ ! -v FILEBROWSER_REINSTALL ]]; then
	if [[ -e ~/.local/bin/filebrowser ]]; then
		echo "filebrowser already installed, skipping. Set FILEBROWSER_REINSTALL to force reinstall."
		exit 0
	fi
fi

mkdir -p ~/.local/bin

VERSION=${FILEBROWSER_VERSION:-"v1.3.3-stable"}

wget --quiet https://github.com/gtsteffaniak/filebrowser/releases/download/$VERSION/linux-arm64-filebrowser -O ~/.local/bin/filebrowser
chmod +x ~/.local/bin/filebrowser

pido install -m 655 -D -t ${MAIN_USER_HOME}/.config/filebrowser/ files/config.yaml
pido install -m 655 -D -t ${MAIN_USER_HOME}/.config/filebrowser/ files/custom.css

systemctl-user enable ./files/filebrowser-helper.service
systemctl-user enable ./files/filebrowser.service
