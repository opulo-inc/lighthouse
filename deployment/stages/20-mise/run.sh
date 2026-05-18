#!/bin/bash
set -euo pipefail

source ../../common.sh

# This snippet is from https://mise.jdx.dev/installing-mise.html#apt

install -dm 755 /etc/apt/keyrings
curl -fSs https://mise.en.dev/gpg-key.pub | sudo tee /etc/apt/keyrings/mise-archive-keyring.asc 1>/dev/null
echo "deb [signed-by=/etc/apt/keyrings/mise-archive-keyring.asc] https://mise.en.dev/deb stable main" | sudo tee /etc/apt/sources.list.d/mise.list

apt-get -qq update -y
apt-get -qq install -y mise git

sudo -u "$MAIN_USER" mise settings trusted_config_paths=/
