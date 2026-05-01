#!/bin/bash
set -euo pipefail

# The deployment scripts are designed to work against a non-running host so they can be used in the future to generate
# an image using the same scripts. As such, any configuration and setup does not take place until system reboot. This
# does that part.

if systemctl is-system-running | grep -q "offline"; then
	echo "system is not running (in chroot or docker), not attempting reboot"
else
	echo "rebooting, have fun!"
	systemctl reboot
fi
