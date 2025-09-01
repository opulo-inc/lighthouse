# Vignettes overview

> @theacodes, Dec 6th, 2023

Glimmer's initial development focused on a series of *vignettes*, deep-dive proof of concepts intended to find workable solutions to major technical hurdles. [The initial proposal][vignette-proposal] outline eight vignettes:

1. **Repository and tooling** - setting up this GitHub repo and project boilerplate.
2. **Camera capture** - efficiently capturing video from both cameras at the same time. See the [camera capture tech report](./camera-capture.md).
3. **Video streaming** - efficiently streaming both camera feeds and machine vision output. See the [video streaming tech report](./video-streaming.md).
4. **Camera control** -- controling and persisting camera settings. See the [camera control tech report](./camera-capture.md).
5. **Machine vision** - combining capture, streaming, and control into a proof of concept machine vision application. See the [machine vision tech report](./machine-vision.md).
6. **Machine control** - communicating with and controlling the LumenPnP over USB serial.
7. **Client/host RPC** - bidirectional, real-time communication between the host and client.
8. **Stateful application skeleton** - basic setup for a stateful application, ready to build out Glimmer's full functionality.

[vignette-proposal]: https://docs.google.com/document/d/1wp_1yaa28ViU9FTqfF7plL_B6G2eGWdqb2ok9O12Qa4/edit?usp=sharing


## Preparing a host

The vignettes are intended to be run on a **64-bit** Raspberry Pi 4 host with Python 3.12.

First, make sure you're running **64-bit** Raspberry Pi OS:

```
$ uname -a
Linux rpi4-one 6.1.21-v8+ #1642 SMP PREEMPT Mon Apr  3 17:24:16 BST 2023 aarch64 GNU/Linux
```

You should see `aarch64`

Working from a fresh Raspberry Pi OS image, you'll need to install:

```bash
sudo apt install -y \
    build-essential \
    curl \
    gdb \
    git \
    lcov \
    libbsd-dev \
    libbz2-dev \
    libevent-dev \
    libffi-dev \
    libgdbm-compat-dev \
    libgdbm-dev \
    libjpeg62-turbo \
    libjpeg-dev \
    liblzma-dev \
    libncurses5-dev \
    libncursesw5-dev \
    libreadline-dev \
    libsqlite3-dev \
    libssl-dev \
    libsystemd-dev \
    lzma \
    lzma-dev \
    make \
    pkg-config \
    uuid-dev \
    wget \
    xz-utils \
    zlib1g-dev
```

Install `uv`:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Before continuing, **log out** and log back in.

Use `uv` to install Python 3.13:

```bash
uv python install 3.13
```

Install `fnm` and `node`:

```bash
curl -fsSL https://fnm.vercel.app/install | bash
```

You'll next need to download and compile [ustreamer]:

```bash
cd ~
git clone https://github.com/pikvm/ustreamer.git
cd ustreamer
make
ln -s /home/$USER/ustreamer/ustreamer ~/.local/bin/ustreamer
```

[ustreamer]: https://github.com/pikvm/ustreamer


Add the user to the appropriate groups:

```bash
sudo usermod --append --groups dialout,video,plugdev,staff,render
```


## Running vignettes

The vignettes live in the `./vignettes` directory of the repository and are organized as a small Python project, so that you can use [hatch] to run them:

```bash
cd vignettes/
hatch run vision
```

[hatch]: https://hatch.pypa.io/latest/
