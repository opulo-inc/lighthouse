#!/bin/bash
set -euo pipefail

source ../../common.sh

# TODO: NOTE: For the time being we're distributing this as a zip file that us (or the users) will need to unzip into
# the main user's home directory (`~/glimmer`). This is because it's still a private repo and we don't want to deal with
# access tokens or other shenanigans.

GLIMMER_ROOT="$MAIN_USER_HOME/glimmer"

if [[ ! -d $GLIMMER_ROOT ]]; then
	echo "Expected glimmer sources at $GLIMMER_ROOT"
fi

# Install system-level dependencies

apt-get -qq install -y libgl1 libegl1

# Pre-install all the necessary tools using mise

pushdq "$(pwd)"

cd "$GLIMMER_ROOT"
pido mise trust .

cd "$GLIMMER_ROOT/host"
pido mise trust .
pido mise install
pido mise run install

cd "$GLIMMER_ROOT/client"
pido mise trust .
pido mise install
pido mise run install

cd "$GLIMMER_ROOT/proxy"
pido mise trust .
pido mise install

popdq

# Install starting settings.toml if it doesn't exist

SETTINGS_DIR="$MAIN_USER_HOME/.config/glimmer/dogfood"

if [[ ! -d "$SETTINGS_DIR" ]]; then
	pido mkdir -p "$SETTINGS_DIR"
	echo "Created $SETTINGS_DIR"
fi
if [[ ! -f "$SETTINGS_DIR/settings.toml" ]]; then
	pido install -m 644 "$GLIMMER_ROOT/deployment/stages/30-glimmer/files/settings.toml" "$SETTINGS_DIR/"
	echo "Copied default settings.toml"
fi
if [[ ! -f "$SETTINGS_DIR/job.toml" ]]; then
	pido touch "$SETTINGS_DIR/job.toml"
	echo "Created empty job.toml"
fi

# Setup systemd services to run everything

# Same as loginctl enable-linger pi, but doesn't require systemd to be currently running.
mkdir -p /var/lib/systemd/linger
touch /var/lib/systemd/linger/pi

systemctl-user() {
	pido systemctl --user "$@"
}

systemctl-user enable ./files/proxy.service
systemctl-user enable ./files/host.service
systemctl-user enable ./files/client.service
