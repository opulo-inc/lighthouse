# Glimmer deployment instructions

This file provides instructions on deploying Glimmer to a fresh Raspberry Pi or upgrading one in-place.

## Prerequisites

- A Raspberry Pi 4B with at least 4GB of RAM
- An SD with 16GB or more space
- A host computer (Mac, Linux, or WSL) to prepare the Pi's SD card and run these scripts
- An SD card reader for the host computer

## Install the Raspberry Pi Imager

You'll need the [Raspberry Pi Imager][imager], at least **version 2**, installed on your host machine.

1. For MacOS and Windows, [download and run the installer](https://www.raspberrypi.com/software/).
2. For Linux users, you should use the AppImage, open a terminal and do this:

   ```bash
   wget https://downloads.raspberrypi.com/imager/imager_latest_amd64.AppImage \
        && chmod +x \
        && sudo ./imager_latest_amd64.AppImage
   ```

[imager]: https://www.raspberrypi.com/documentation/computers/getting-started.html#imager-install

## Preparing the SD card

This only needs to be done for a new Pi or SD Card. If you're updating Glimmer, skip to the next section.

1. Put the SD card into your host computer.
2. Open the *Raspberry Pi Imager*.
3. It will ask you which device, select **Raspberry Pi 4**.
4. It will ask you which OS, select **Raspberry Pi OS (other)** then **Raspberry Pi OS Lite (64-bit)**.
5. It will ask you to pick a storage device, select your SD card.
6. It will ask for you a hostname, you can keep it as `raspberry` or use something more specific like `glimmer`. Remember this for later.
7. Continue until it asks you for a username and password. You can leave the username as `pi` to keep things simple. If you change it, remember it for later.
8. It will ask you for Wi-Fi details. If you're going to use Ethernet, you can leave this blank and click *next* to continue. Otherwise, fill in your Wi-Fi details.
9. It will ask you to configure SSH access. Make sure **Enable SSH** is on. You can leave the authentication as password authentication, though if you're comfortable with SSH keys you can also do that.
10. It will ask you to configure Raspberry Pi Connect. You can leave this **off**.
11. Start writing the image and grab some tea.

## Connecting the Pi with the machine

If you haven't already, connect your Raspberry Pi to your machine:

1. Connect both camera USB cables to the Pi's USB ports.
2. Connect the motherboard's USB cable to the Pi.

Additionally, you might want to consider:

1. If your Pi included heatsinks and/or a fan, it might be a good idea to go ahead and add those.

## Bring the Pi up

1. Disconnect the Pi from power if it's powered.
2. Insert the SD card into the Pi. The slot is on the bottom and it's **not** spring loaded.
3. Reconnect power to the Pi and wait a minute or two for it to boot.
4. Make sure that it's connected to the network using your host computer to `ping raspberry.local` (Note that if you picked a different hostname, use that in place of `raspberry`). If you can't ping it, see [Raspberry Pi's guide on remote access][pi-remote].
5. Ensure you can ssh into the Pi using `ssh pi@raspberry.local`, again noting that if you picked a different username or hostname you'll need to replace `pi` and `raspberry` respectively.
6. If you can ping and ssh into your Pi, you're ready to install! You can exit the ssh session for the next section.

[pi-remote]: https://www.raspberrypi.com/documentation/computers/remote-access.html#resolve-raspberrypi-local-with-mdns

## Deploy Glimmer

You should have been given a `glimmer-deploy-{version}.tar.gz` archive. Download this onto the host machine, extract it (`tar xzf glimmer-deploy-{version}.tar.gz`), it should contain:

- `README.md` which is this file
- `deploy.sh` which is the deployment script
- `glimmer.tar.gz` which is the deployment archive

Then open a terminal and `cd` into where you extracted the archive and run `./deploy.sh`. It will handle copying over files and running the installer on the Pi over ssh. It will prompt you for the user's password a few times. Once it's finished, your Pi should restart and begin running Glimmer.

If anything goes wrong, the script will save all of the output to a `deploy.log` file. Send that over and we'll figure out what went wrong.

## Open Glimmer

Once deployed, You should be able to open `https://raspberry.local` in your web browser (again replacing `raspberry` with your selected hostname if different). You may see an "insecure site" warning, this can be ignored - it's because Glimmer uses a self-signed HTTPS certificate.

## Next steps

If you're upgrading Glimmer, you should be good to go! If this is a fresh install, there's a few more steps before you can get going:

- Your OpenPnP configuration will need to be imported. You'll send us your `~/.openpnp2` directory and we'll do the rest.
- Your feeders will need to be set up manually in `job.toml` and will need to have their pick positions set. We'll help you do that.

You can edit your configuration files by going to `https://raspberry.local/files`.
