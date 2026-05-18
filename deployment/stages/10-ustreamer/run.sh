#!/bin/bash
set -euo pipefail

source ../../common.sh

if [[ ! -v USTREAMER_REBUILD ]]; then
	if [[ -e /usr/local/bin/ustreamer ]]; then
		echo "ustreamer already installed, skipping. Set USTREAMER_REBUILD to force rebuild."
		return
	fi
fi

apt-get -qq install -y \
	libjpeg62-turbo-dev \
	libevent-dev \
	libjpeg62-turbo \
	libbsd-dev

BUILD_DIR=/tmp/build-ustreamer

mkdir -p $BUILD_DIR
pushdq $BUILD_DIR

VERSION=${USTREAMER_VERSION:-"v6.56"}

echo "downloading ustreamer source..."
wget --quiet https://github.com/pikvm/ustreamer/archive/refs/tags/$VERSION.zip -O ustreamer.zip
echo "extracting..."
unzip -qq -o ustreamer.zip
rm ustreamer.zip

cd "$(/bin/ls -t1 -d ./*/ | head -n1)"

echo "building..."
export PREFIX="/opt/ustreamer"
make -j "$(nproc)"
make install

if [[ -e /usr/local/bin/ustreamer ]]; then
	rm /usr/local/bin/ustreamer
fi

ln -s /opt/ustreamer/bin/ustreamer /usr/local/bin/ustreamer

popdq

rm -rf $BUILD_DIR
