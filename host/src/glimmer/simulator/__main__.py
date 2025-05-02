# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import logging

from .dotrun import set_running_instance
from .shells.mjpeg_stream_shell import MJPEGStreamShell
from .shells.virtual_serial_shell import VirtualSerialShell
from .simulator import Simulator


def _main():
    simulator = Simulator()

    try:
        with VirtualSerialShell.create(simulator=simulator, read_timeout=1) as shell:
            set_running_instance(shell.port.client_tty)
            logging.success(f"Simulator listening on {shell.port.client_tty}")

            with MJPEGStreamShell.create(simulator=simulator) as mjpeg_shell:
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
