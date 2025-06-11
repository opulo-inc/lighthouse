# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import os

from glimmer.common import logging

from .dotrun import RunningInstance, set_running_instance
from .shells.mjpeg_stream_shell import MJPEGStreamShell
from .shells.virtual_serial_shell import VirtualSerialShell
from .simulator import Simulator


def _main():
    simulator = Simulator()

    try:
        with (
            VirtualSerialShell.create(simulator=simulator, read_timeout=1) as shell,
            MJPEGStreamShell.create(simulator=simulator) as mjpeg_shell,
        ):
            logging.success(f"Simulator listening on {shell.port.client_tty}")

            runfile = set_running_instance(
                RunningInstance(
                    pid=os.getpid(),
                    port=shell.port.client_tty,
                    top_camera_url=mjpeg_shell.top_camera_url,
                    bottom_camera_url=mjpeg_shell.bottom_camera_url,
                    overview_camera_url=mjpeg_shell.overview_camera_url,
                )
            )

            logging.info(f"runfile {runfile} created")

            mjpeg_shell.update()
            while True:
                did_change = shell.process_once()
                if did_change:
                    mjpeg_shell.update()

    except KeyboardInterrupt:
        logging.info("Interrupted, shutting down.")

    finally:
        pass


if __name__ == "__main__":
    _main()
