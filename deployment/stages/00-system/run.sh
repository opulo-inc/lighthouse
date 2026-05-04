#!/bin/bash
set -euo pipefail

# Update packages and clean up remaining files
apt-get update -qq
apt-get upgrade -qq -y
apt-get -qq -y autoremove
apt-get -qq -y clean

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
