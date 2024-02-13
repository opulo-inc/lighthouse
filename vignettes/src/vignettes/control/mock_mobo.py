# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Creates a "mock" serial port that emulates the Lumen mobo.

To run:

    cd ./vignettes
    hatch run machine-control-mock-mobo
"""

import argparse
import os
import pty
import sys
import time

from vignettes.common import log

from .machine import gcode


def listener(server_fd, delay: float = 0):
    i2c_addr = 0
    i2c_buf = []

    port = os.fdopen(server_fd, mode="wb+")  # , encoding="ascii", newline="\n")

    while True:
        recv = port.readline().strip()
        log(f"recv: {recv}")

        cmd = recv.split(b" ")[0].strip()

        match cmd:
            case b"M114":
                # Report position
                port.write(b"X:0.00 Y:127.00 Z:145.00 E:0.00 Count X: 0 Y:10160 Z:116000\n")

            case b"M115":
                # Firmware info
                port.write(b"FIRMWARE_NAME:Marlin 1.1.0 (Github) PROTOCOL_VERSION:1.0 MACHINE_TYPE:RepRap\n")

            case b"M260":
                # i2c send
                pairs = gcode.decode(recv.decode("utf-8"))

                if "R" in pairs:
                    i2c_buf.clear()

                if "A" in pairs:
                    i2c_addr = int(pairs["A"])

                if "B" in pairs:
                    i2c_buf.append(int(pairs["B"]))

                if "S" in pairs:
                    log(f"I2C send to 0x{i2c_addr:02x}: {i2c_buf}")
                    i2c_buf.clear()

            case b"M261":
                # i2c request
                pairs = gcode.decode(recv.decode("utf-8"))
                addr = int(pairs["A"])
                count = int(pairs["B"])
                # style = int(pairs["S"])
                log(f"I2C read {count} bytes from 0x{addr:0x}")

                resp = 1
                port.write(f"echo:i2c-reply: from:{addr} bytes:{count} data:{resp:02x}\n".encode("utf-8"))

            case b"M485":
                # r485 request
                port.write("rs485-reply: 0001000DE3000026800B5055530420383037\n".encode("utf-8"))

            case _:
                log(f"unknown command {cmd}")

        # simulate delay
        time.sleep(delay)

        port.write(b"ok\n")
        port.flush()


def main(*args):
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--delay", type=float, default=0.01, help="Introduce a delay between receiving and replying.")
    args = parser.parse_args(args)

    server_fd, client_fd = pty.openpty()

    print(f"Listening on {os.ttyname(client_fd)}")

    listener(server_fd, delay=args.delay)


if __name__ == "__main__":
    main(*sys.argv[1:])
