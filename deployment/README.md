# Deployment

This directory contains scripts and such for deploying Glimmer onto a Raspberry Pi.

At the moment this is designed to work on an already running Raspberry Pi running Raspberry Pi OS Lite (64-bit) Eventually we want to have a custom Raspberry Pi OS image that can be used with the Raspberry Pi Imager.

## Overview

There's two separate components here:

- The **deployer** is the operator-facing part. This is what we'll give to them to run on their computer to setup their Raspberry Pi. The deployer copies over the code and runs the installer.
- The **installer** is the part that runs on the Raspberry Pi itself and handles installing packages and setting up Glimmer using systemd services.

## Building the deployer

Use `mise run build` to build a `glimmer-deploy-{hash}.tar.gz` file. This archive will contain the `deploy.sh` script and its README along with an archive of the Glimmer codebase. This archive is given to operators where they can extract it and follow the instructions in the included README to deploy Glimmer onto their Pi.

## How the installer works

The installer runs through a set of **stages** that each apply a narrow set of changes to the Raspberry Pi. These stages are in `./installer/stages`.

1. `00-system` does low-level Linux configuration. This includes allowing the default user to use sudo without a password, allowing user services to bind to ports 80 and 443, and increasing the memory the network is allowed to use.
2. `10-ustreamer` builds ustreamer from source and installs it to `/usr/local/bin/ustreamer`. This is done because ustreamer doesn't currently have any up-to-date binary distributions for Raspberry Pi. We can eventually replace this by pre-building ustreamer and just copying the binary here.
3. `20-mise` installs [mise](https://mise.en.dev/) which will be used to install Glimmer's binary dependencies (node, python, caddy, etc.)
4. `30-glimmer` uses `mise` to install the dependencies for the client, host, and proxy. It then installs a set of [systemd user services](https://wiki.archlinux.org/title/Systemd/User) run everything.
5. `40-filebrowser` sets up an instance of [filebrowser](https://github.com/gtsteffaniak/filebrowser), a web-based file manager and editor which lets operators edit config files from their browser. The proxy exposes this via `https://{hostname}/files`.
6. `90-reboot` just reboots the system, which will automatically start all of glimmer's services on the next boot.

Because glimmer is running as systemd user services, you can use standard systemd tools to interact with everything. For example, you can run:

- `systemctl --user status proxy client host` to get the status of all of glimmer's service.
- `systemctl --user restart host` to restart the host.

## Testing the installer

The installer can be tested using a mock environment inside of a Docker container. Run `mise run test` to do it. Note that this is *super* experimental and it's only been tested on a macOS ARM host.

- `stages/` contain each *stage* executed by the installer. Each stage is intended to have a narrow scope so they can be idependently tested if needed.
