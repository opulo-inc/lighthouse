#!/bin/bash
set -euo pipefail

apt-get install -y -q \
	libjpeg62-turbo-dev \
	libevent-dev \
	libjpeg62-turbo \
	libbsd-dev

BUILD_DIR=/tmp/build-ustreamer

mkdir -p $BUILD_DIR
pushd $BUILD_DIR >/dev/null

# TODO: Make the version configurable

VERSION=v6.56

echo "downloading ustreamer source..."
wget --quiet https://github.com/pikvm/ustreamer/archive/refs/tags/$VERSION.zip -O ustreamer.zip
echo "extracting..."
unzip -qq ustreamer.zip
rm ustreamer.zip

# shellcheck disable=SC2035
cd "$(/bin/ls -t1 -d */ | head -n1)"

echo "building..."
export PREFIX="/opt/ustreamer"
make -j "$(nproc)"
make install

if [[ -e /usr/local/bin/ustreamer ]]; then
	rm /usr/local/bin/ustreamer
fi

ln -s /opt/ustreamer/bin/ustreamer /usr/local/bin/ustreamer

popd >/dev/null

rm -rf $BUILD_DIR
