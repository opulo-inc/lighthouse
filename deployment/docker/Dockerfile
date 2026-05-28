# This dockerfile is used exclusively for *testing* the bootstrap scripts.

FROM --platform=linux/arm64 debian:trixie

RUN apt-get update -qq

# These are the packages listed in Pi-Gen's stage 2 (lite) packages file, excluding packages found only in the raspberry
# pi sources.
# See: https://github.com/RPi-Distro/pi-gen/blob/4ad56cc850fa60adcc7f07dc15879bc95cc1d281/stage2/01-sys-tweaks/00-packages
RUN apt-get install -qq -y \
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

# Pi user setup
# See: https://github.com/RPi-Distro/pi-gen/blob/4ad56cc850fa60adcc7f07dc15879bc95cc1d281/stage2/01-sys-tweaks/01-run.sh
RUN <<EOF
adduser --disabled-login --gecos "" pi
usermod -s /bin/bash pi
for GRP in input spi i2c gpio; do
		groupadd -f -r "$GRP"
done
for GRP in adm dialout cdrom audio sudo video games plugdev input gpio spi i2c netdev render; do
    adduser pi $GRP
done
EOF

# systemctl shim
COPY --chmod=a+rx deployment/docker/systemctl /usr/bin/systemctl

# Copy over source and run install script.
WORKDIR /home/pi
COPY --exclude=.git --exclude=datasets --exclude=.venv --exclude=node_modules --chown=pi:pi . glimmer

ARG STAGE_LIST=all
ENV STAGE_LIST=${STAGE_LIST}
RUN /home/pi/glimmer/deployment/installer/install.sh

# This is a basic test to make sure everything was installed
USER pi
ENV CI=1
ENV MISE_VERBOSE=1
RUN <<EOF
    cd ~/glimmer/host
    mise exec -- python3 --version
    mise exec -- python3 -c "import glimmer.__about__; print(glimmer.__about__.VERSION)"
    cd ~/glimmer/client
    mise run build
    cd ~
    ~/.local/bin/filebrowser version
EOF
