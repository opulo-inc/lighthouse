# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import argparse
import os
from pathlib import Path

from glimmer.common import logging, resources

from .dotrun import RunningInstance, set_running_instance
from .shells.configfile_shell import load_config
from .shells.mjpeg_stream_shell import MJPEGStreamShell
from .shells.virtual_serial_shell import VirtualSerialShell
from .simulator import Simulator


def _main():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument(
        "--config",
        type=Path,
        help="optional TOML config file to load. See ConfigFileShell for details. Loads the ring-light board by default",
        default=resources.path("default.toml"),
    )
    args = parser.parse_args()

    simulator = Simulator()

    if args.config:
        config = load_config(simulator, args.config)
        logging.success(f"Loaded config from {args.config}")
    else:
        config = None

    try:
        with (
            VirtualSerialShell.create(simulator=simulator, read_timeout=1) as shell,
            MJPEGStreamShell.create(simulator=simulator) as mjpeg_shell,
        ):
            if config is not None:
                config.gcode.apply(shell.gcode_shell)

            logging.success(f"Simulator listening on {shell.port.client_tty}")

            runfile = set_running_instance(
                RunningInstance(
                    pid=os.getpid(),
                    port=shell.port.client_tty,
                    top_camera_url=mjpeg_shell.top_camera_url,
                    bottom_camera_url=mjpeg_shell.bottom_camera_url,
                    overview_camera_url=mjpeg_shell.overview_camera_url,
                    boardview_camera_url=mjpeg_shell.boardview_camera_url,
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
