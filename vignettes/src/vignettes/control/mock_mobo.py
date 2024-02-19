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
from decimal import Decimal

from vignettes.common import log

from .machine import gcode
from .photon import packets


def listener(server_fd, delay: float = 0):
    position_mode = "absolute"
    axes = [Decimal(0), Decimal(0), Decimal(0), Decimal(0), Decimal(0)]
    i2c_addr = 0
    i2c_buf = []
    i2c_count = 0

    port = os.fdopen(server_fd, mode="wb+")

    def writeln(v: str):
        port.write((v + "\n").encode("utf-8"))

    while True:
        recv = port.readline().strip().decode("utf-8")
        log(f"🡰 {recv}")

        cmd = recv.split(" ")[0].strip()

        match cmd:
            case "G0":
                pairs = gcode.decode(recv)

                if position_mode == "absolute":
                    axes[0] = pairs.get("X", axes[0])
                    axes[1] = pairs.get("Y", axes[1])
                    axes[2] = pairs.get("Z", axes[2])
                    axes[3] = pairs.get("A", axes[3])
                    axes[4] = pairs.get("B", axes[4])
                else:
                    axes[0] += pairs.get("X", 0)
                    axes[1] += pairs.get("Y", 0)
                    axes[2] += pairs.get("Z", 0)
                    axes[3] += pairs.get("A", 0)
                    axes[4] += pairs.get("B", 0)

                log(
                    f"Moved {position_mode}, axes now at X:{axes[0]:0.2f} Y:{axes[1]:0.2f} Z:{axes[2]:0.2f} A:{axes[3]:0.2f} B:{axes[4]:0.2f}"
                )

            case "G28":
                pairs = gcode.decode(recv)

                if pairs.get("X"):
                    axes[0] = Decimal(0)
                if pairs.get("Y"):
                    axes[1] = Decimal(0)
                if pairs.get("Z"):
                    axes[2] = Decimal(0)

                log(f"Homed, axes now at X:{axes[0]:0.2f} Y:{axes[1]:0.2f} Z:{axes[2]:0.2f}")

            case "G90":
                position_mode = "absolute"
                log("Now using absolute positioning")

            case "G91":
                position_mode = "relative"
                log("Now using relative positioning")

            case "M17":
                log("Steppers disabled")

            case "M18":
                log("Steppers enabled")

            case "M106":
                log("Fan(s) enabled")

            case "M107":
                log("Fan(s) disabled")

            case "M114":
                log("Reporting position")
                writeln(f"X:{axes[0]:0.2f} Y:{axes[1]:0.2f} Z:{axes[2]:0.2f} A:{axes[3]:0.2f} B:{axes[4]:0.2f}")

            case "M115":
                log("Reporting firmware info")
                writeln("FIRMWARE_NAME:Marlin 1.1.0 (Github) PROTOCOL_VERSION:1.0 MACHINE_TYPE:RepRap")

            case "M150":
                pairs = gcode.decode(recv)
                r = int(pairs.get("R", 0))
                g = int(pairs.get("U", 0))
                b = int(pairs.get("B", 0))
                color = f"#{r:02x}{g:02x}{b:02x}"
                log(f"[{color}]Ring lights set to {color}[/]")

            case "M260":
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
                pairs = gcode.decode(recv)
                addr = int(pairs["A"])
                count = int(pairs["B"])
                # style = int(pairs["S"])
                log(f"I2C read {count} bytes from 0x{addr:0x}")

                i2c_count += 1
                writeln(f"echo:i2c-reply: from:{addr} bytes:{count} data:{i2c_count:02x}")

            case "M485":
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
                    case packets.MoveFowardCommand() | packets.MoveBackwardCommand():
                        resp = packets.MoveResponse(
                            to_addr=command.from_addr,
                            from_addr=command.to_addr,
                            packet_id=command.packet_id,
                            status=packets.ResponseStatus.OK,
                            expected_time=64,
                        )
                    case packets.GetFeederAddressCommand():
                        resp = packets.Response(
                            to_addr=command.from_addr,
                            from_addr=command.uuid[-1],
                            packet_id=command.packet_id,
                            status=packets.ResponseStatus.OK,
                        )
                    case packets.ProgramFeederFloorAddressCommand():
                        resp = packets.Response(
                            to_addr=command.from_addr,
                            from_addr=command.uuid[-1],
                            packet_id=command.packet_id,
                            status=packets.ResponseStatus.OK,
                        )
                    case _:
                        log("Unhandled RS-485 command")

                if resp is not None:
                    writeln(f"rs485-reply: {resp.pack().hex()}")
                else:
                    writeln("rs485-reply: TIMEOUT")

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

    log(f"Listening on {os.ttyname(client_fd)}")

    listener(server_fd, delay=args.delay)


if __name__ == "__main__":
    main(*sys.argv[1:])
