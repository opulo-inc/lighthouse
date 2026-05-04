#!/bin/bash
set -euo pipefail

# TODO: NOTE: For the time being we're distributing this as a zip file that us (or the users) will need to unzip into
# the pi user's home directory (`~/glimmer`). This is because it's still a private repo and we don't want to deal with
# access tokens or other shenanigans.

GLIMMER_ROOT="/home/pi/glimmer"

if [ ! -d $GLIMMER_ROOT ]; then
	echo "Expected glimmer sources at $GLIMMER_ROOT"
fi

pido() {
	sudo -u pi XDG_RUNTIME_DIR="/run/user/$(id -u pi)" "$@"
}

# Install system-level dependencies

sudo apt-get install -y libgl1

# Pre-install all the necessary tools using mise

pushd "$(pwd)" >/dev/null

cd "$GLIMMER_ROOT/host"
pido mise install
pido mise run install

cd "$GLIMMER_ROOT/client"
pido mise install
pido mise run install

cd "$GLIMMER_ROOT/proxy"
pido mise install

popd >/dev/null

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
