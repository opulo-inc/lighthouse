#!/bin/bash
set -euo pipefail

# Update packages and clean up remaining files
apt-get update -q
apt-get upgrade -q -y
apt-get install -y -q systemd-oomd
apt-get -q -y autoremove
apt-get -q -y clean

# Sysctl
install -m 644 files/90-allow-rootless-port-80.conf /etc/sysctl.d/
install -m 644 files/91-increase-net-mem.conf /etc/sysctl.d/
# sysctl --quiet --system

# Network manager
install -m 644 files/default-wifi-powersave-off.conf /etc/NetworkManager/conf.d/

# Passwordless sudo
install -m 644 files/90_pi-nopasswd /etc/sudoers.d/

# Permissions and groups
usermod -a -G "tty,dialout" pi

# Enable pressure stall information, used for systemd-oomd
CMDLINE="/boot/firmware/cmdline.txt"

if grep -q -e "psi=1" $CMDLINE; then
	sed $CMDLINE -e "s|$| psi=1|" -i
fi

# Enable systemd-oomd
sudo systemctl enable --now systemd-oomd
