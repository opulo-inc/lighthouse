# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Creates a "mock" serial port that emulates the Lumen mobo.

To run:

    cd ./vignettes
    hatch run machine-control-mock-mobo
"""

import os
import pty
import sys


def listener(server_fd):
    port = os.fdopen(server_fd, mode="wb+")  # , encoding="ascii", newline="\n")

    while True:
        cmd = port.readline().strip()
        print(f"command: {cmd}")

        match cmd:
            case b"M114":
                # Report position
                port.write(b"X:0.00 Y:127.00 Z:145.00 E:0.00 Count X: 0 Y:10160 Z:116000\n")
            case b"M115":
                # Firmware info
                port.write(b"FIRMWARE_NAME:Marlin 1.1.0 (Github) PROTOCOL_VERSION:1.0 MACHINE_TYPE:RepRap\n")
            case _:
                print(f"unknown command {cmd}")

        port.write(b"ok\n")
        port.flush()


def main(*args):
    server_fd, client_fd = pty.openpty()

    print(f"Listening on {os.ttyname(client_fd)}")

    listener(server_fd)


if __name__ == "__main__":
    main(*sys.argv[1:])
