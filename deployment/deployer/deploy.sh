#!/bin/bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

COLUMNS=$(tput cols)
C_RED="\e[0;31;1m"
C_GREEN="\e[0;32;1m"
C_CYAN="\e[0;36;1m"
C_RESET="\e[0m"

function _cmsg() {
	local color="${1:-$C_RESET}"
	shift
	local message="${1:--}"
	if [ "${message}" == "-" ]; then message=$(cat -); fi
	printf "%b%s%b\n" "${color}" "${message}" "${C_RESET}"
}

function _msg() {
	_cmsg "${C_RESET}" "$@"
}

function _fail_msg() {
	_cmsg "${C_RED}" "$@"
	exit 1
}

function _success_msg() {
	_cmsg "${C_GREEN}" "$@"
}

function _info_msg() {
	_cmsg "${C_CYAN}" "$@"
}

function _banner_msg() {
	local message="${1:--}"
	if [ "${message}" == "-" ]; then message=$(cat -); fi

	local banner
	banner="$(printf "%*s" "${COLUMNS}" "")"
	banner="${banner// /*}"

	_cmsg "${C_CYAN}" <<-EOF

		${banner}

		${message}

		${banner}

	EOF
}

function usage {
	_msg - <<-EOF
		Usage: $0 -u|--user <user> -h|--host <host>

		Deploys or updates Glimmer onto a remote Raspberry Pi

		Options:
			-u, --user   The username on the Pi, usually pi
			-h, --host   The hostname for the pi, typically raspberrypi.local
	EOF
	exit "${1:-0}"
}

function prompt_input() {
	echo "$2"

	read -e -r -p "> " "$1"

	if [[ -z ${!1} ]]; then
		_fail_msg "Input cannot be empty"
	fi
}

while [[ $# -gt 0 ]]; do
	case $1 in
	--help)
		usage
		;;
	-u | --user)
		PI_USER="$2"
		shift
		shift
		;;
	-h | --host)
		PI_HOST="$2"
		shift
		shift
		;;
	*)
		_fail_msg "Unknown option: $1"
		;;
	esac
done

if [[ ! -f glimmer.tar.gz ]]; then
	_fail_msg <<-EOF
		Expected glimmer.tar.gz to be present and next to this script.

		If you're running this from the Glimmer repository, use \`mise deploy\` instead.

	EOF
fi
if [[ -z ${PI_USER+x} ]]; then
	prompt_input PI_USER "Enter the username for the Pi, this is usually pi unless you changed it in the Imager"
fi
if [[ -z ${PI_HOST+x} ]]; then
	prompt_input PI_HOST "Enter the hostname for the Pi, this is usually raspberrypi.local unless you changed it in the Imager"
fi

_banner_msg <<-EOF
	Deploying Glimmer to ${PI_USER}@${PI_HOST}

	NOTE: You will be prompted for the password to the ${PI_USER} account a few times during this process.
EOF

_info_msg "Copying source archive to the Pi..."

scp glimmer.tar.gz "${PI_USER}@${PI_HOST}:~"

_success_msg "Archive copied!"

_info_msg "Extracting archive on the Pi..."

ssh "${PI_USER}@${PI_HOST}" -- "tar xzf ~/glimmer.tar.gz"

_success_msg "Files extracted!"

_banner_msg <<-EOF
	Ready to run the installer.

	This script will connect to the Pi and run the installer script, which might may ask for the user password a
	few more times for ssh and for sudo access on the Pi.

	This script may take a few minutes, but should not hang or get stuck unless there is a connection issue.

	NOTE: Output will also be saved to deploy.log in case anything goes wrong.
EOF

_info_msg "Running installer on the Pi..."

script -q deploy.log ssh -t "${PI_USER}@${PI_HOST}" -- "sudo ~/glimmer/deployment/installer/install.sh"

_success_msg "Installer finished!"

_banner_msg <<-EOF
	Installation complete!

	The Pi will now restart to apply all changes. This may take a few minutes.

	Once the Pi has restarted, you should be able to access Glimmer at https://${PI_HOST}

	NOTE: The first time you connect, your browser may warn you about an untrusted certificate. This is expected, as
	Glimmer uses a self-signed certificate. You can safely ignore this warning and proceed to the site.
EOF

_success_msg "Deployment complete!"
