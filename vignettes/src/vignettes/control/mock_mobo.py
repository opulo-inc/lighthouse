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
from .photon import packets


def listener(server_fd, delay: float = 0):
    i2c_addr = 0
    i2c_buf = []
    i2c_count = 0

    port = os.fdopen(server_fd, mode="wb+")

    def writeln(v: str):
        port.write((v + "\n").encode("utf-8"))

    while True:
        recv = port.readline().strip().decode("utf-8")
        log(f"recv: {recv}")

        cmd = recv.split(" ")[0].strip()

        match cmd:
            case "M114":
                # Report position
                writeln("X:0.00 Y:127.00 Z:145.00 E:0.00 Count X: 0 Y:10160 Z:116000")

            case "M115":
                # Firmware info
                writeln("FIRMWARE_NAME:Marlin 1.1.0 (Github) PROTOCOL_VERSION:1.0 MACHINE_TYPE:RepRap")

            case "M150":
                # LED
                pairs = gcode.decode(recv)
                r = int(pairs.get("R", 0))
                g = int(pairs.get("U", 0))
                b = int(pairs.get("B", 0))
                color = f"#{r:02x}{g:02x}{b:02x}"
                log(f"[{color}]Ring lights set to {color}[/]")

            case "M260":
                # i2c send
                pairs = gcode.decode(recv)

                if "R" in pairs:
                    i2c_buf.clear()

                if "A" in pairs:
                    i2c_addr = int(pairs["A"])

                if "B" in pairs:
                    i2c_buf.append(int(pairs["B"]))

                if "S" in pairs:
                    log(f"I2C send to 0x{i2c_addr:02x}: {i2c_buf}")
                    i2c_buf.clear()

            case "M261":
                # i2c request
                pairs = gcode.decode(recv)
                addr = int(pairs["A"])
                count = int(pairs["B"])
                # style = int(pairs["S"])
                log(f"I2C read {count} bytes from 0x{addr:0x}")

                i2c_count += 1
                writeln(f"echo:i2c-reply: from:{addr} bytes:{count} data:{i2c_count:02x}")

            case "M485":
                # r485 request
                payload = recv[5:]
                request_bytes = bytes.fromhex(payload)
                command = packets.Command.decode(request_bytes)

                log(f"RS485 request: {command}")

                resp = None
                match command:
                    case packets.GetFeederUUIDCommand():
                        resp = packets.GetFeederUUIDResponse(
                            to_addr=command.from_addr,
                            from_addr=command.to_addr,
                            packet_id=command.packet_id,
                            uuid=bytearray(
                                [0xDE, 0xAD, 0xBE, 0xEF, 0xCA, 0xFE, 0xBA, 0xBE, 0xAA, 0xBB, 0xCC, command.to_addr]
                            ),
                        )
                    case packets.GetProtocolVersionCommand():
                        resp = packets.GetProtocolVersionResponse(
                            to_addr=command.from_addr,
                            from_addr=command.to_addr,
                            packet_id=command.packet_id,
                            version=42,
                        )
                    case packets.InitializeFeederCommand():
                        resp = packets.InitializeFeederResponse(
                            to_addr=command.from_addr,
                            from_addr=command.to_addr,
                            packet_id=command.packet_id,
                            uuid=command.uuid,
                        )
                    case packets.IdentifyFeederCommand():
                        resp = packets.Response(
                            to_addr=command.from_addr,
                            from_addr=command.to_addr,
                            packet_id=command.packet_id,
                            status=packets.ResponseStatus.OK,
                        )
                    case _:
                        log("Unhandled RS-485 command")

                if resp is not None:
                    writeln(f"rs485-reply: {resp.pack().hex()}")

            case _:
                log(f"unknown command {cmd}")

        # simulate delay
        time.sleep(delay)

        writeln("ok")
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
