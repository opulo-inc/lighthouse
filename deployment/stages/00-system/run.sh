#!/bin/bash
set -euo pipefail

source ../../common.sh

# Update packages and clean up remaining files
apt-get -qq update
apt-get -qq upgrade -y
apt-get -qq install -y systemd-oomd
apt-get -qq -y autoremove
apt-get -qq -y clean

# Sysctl
install -m 644 files/90-allow-rootless-port-80.conf -D -t /etc/sysctl.d/
install -m 644 files/91-increase-net-mem.conf -D -t /etc/sysctl.d/
# sysctl --quiet --system

# Network manager
install -m 644 files/default-wifi-powersave-off.conf -D -t /etc/NetworkManager/conf.d/

# Passwordless sudo
install -m 644 files/90_user-nopasswd -D -t /etc/sudoers.d/
sed /etc/sudoers.d/90_user-nopasswd -e "s|MAIN_USER|${MAIN_USER}|" -i

# Permissions and groups
usermod -a -G "tty,dialout" "$MAIN_USER"

# Enable pressure stall information, used for systemd-oomd
CMDLINE="/boot/firmware/cmdline.txt"

if [[ -e $CMDLINE ]]; then
	if grep -q -e "psi=1" $CMDLINE; then
		sed $CMDLINE -e "s|$| psi=1|" -i
	fi
fi

# Enable systemd-oomd
sudo systemctl enable systemd-oomd.service
