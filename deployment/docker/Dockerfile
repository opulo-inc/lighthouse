# This dockerfile is used exclusively for *testing* the bootstrap scripts.

FROM --platform linux/arm64 debian:trixie

RUN apt update

# These are the packages listed in Pi-Gen's stage 2 (lite) packages file, excluding packages found only in the raspberry
# pi sources.
# See: https://github.com/RPi-Distro/pi-gen/blob/4ad56cc850fa60adcc7f07dc15879bc95cc1d281/stage2/01-sys-tweaks/00-packages
RUN apt install -qq -y \
    ssh less fbset sudo psmisc strace ed ncdu \
    console-setup keyboard-configuration debconf-utils parted \
    build-essential manpages-dev bash-completion gdb pkg-config \
    python-is-python3 \
    v4l-utils \
    gpiod \
    avahi-daemon \
    lua5.1 \
    luajit \
    ca-certificates curl \
    usbutils \
    dosfstools \
    apt-listchanges \
    usb-modeswitch \
    libmtp-runtime \
    rsync \
    htop \
    man-db \
    ssh-import-id \
    ethtool \
    ntfs-3g \
    pciutils \
    udisks2 \
    unzip zip p7zip-full \
    file \
    python3-venv

# systemctl shim
COPY --chmod=a+rx deployment/docker/systemctl /usr/bin/systemctl

# Pi user setup
# See: https://github.com/RPi-Distro/pi-gen/blob/4ad56cc850fa60adcc7f07dc15879bc95cc1d281/stage2/01-sys-tweaks/01-run.sh
RUN <<EOF
adduser --disabled-login --gecos "" pi
usermod -s /bin/bash pi
for GRP in input spi i2c gpio; do
		groupadd -f -r "$GRP"
done
for GRP in adm dialout cdrom audio users sudo video games plugdev input gpio spi i2c netdev render; do
    adduser pi $GRP
done
EOF

# Now running the actual install script to test it.
RUN --mount=type=bind,source=../../,target=/home/pi/glimmer \
    ls /home/pi/glimmer && \
    /home/pi/glimmer/deployment/install.sh
