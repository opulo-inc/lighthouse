# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Lumen motherboard simulator used for testing and such.
"""

import os
import pty
import selectors
import time
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Literal

from glimmer.common import logging
from glimmer.subsystems.machineio import gcode
from glimmer.subsystems.photon.protocol import packets

type LightRGBA = tuple[int, int, int, int]


@dataclass
class LumenSimulatorState:
    x_axis: Decimal = field(default_factory=Decimal)
    y_axis: Decimal = field(default_factory=Decimal)
    z_axis: Decimal = field(default_factory=Decimal)
    a_axis: Decimal = field(default_factory=Decimal)
    b_axis: Decimal = field(default_factory=Decimal)
    position_mode: Literal["absolute"] | Literal["relative"] = "absolute"
    position_auto_report_interval: float = 0
    steppers_enabled: bool = True
    top_leds: LightRGBA = (0, 0, 0, 0)
    bottom_leds: LightRGBA = (0, 0, 0, 0)
    left_pump: bool = False
    right_pump: bool = False
    left_valve: bool = False
    right_valve: bool = False
    left_pressure: int = 0
    right_pressure: int = 0
    i2c_addr: int = 0
    i2c_buf: bytearray = field(default_factory=bytearray)
    i2c_count: int = 0
    i2c_mux: int = 0x0
    next_i2c_reply: bytes | None = None
    keepalive: float = 2


class LumenSimulator:
    def __init__(self, *, fd: int):
        super().__init__()
        self.fd = fd
        self.state = LumenSimulatorState()
        self.stop = False
        self.photon = PhotonSimulator()
        self._gcode_log = logging.bind(prefix="gcode")
        self._last_report_time = 0

    def reset(self):
        self.state = LumenSimulatorState()
        self.photon.reset()

    def _writeln(self, line: str):
        __tracebackhide__ = True
        self._gcode_log.debug(line, icon="🡲")
        _ = os.write(self.fd, f"{line}\n".encode("utf-8"))

    def _reply(self, resp: str = "", *, ok: bool = False):
        __tracebackhide__ = True
        if resp:
            self._writeln(f"{resp}")
        if ok:
            self._writeln("ok")

    def _readline(self):
        buf = bytearray()

        while True:
            b = os.read(self.fd, 1)
            if b in (b"\n", b"\r"):
                break
            buf += b

        return buf.decode("utf-8")

    def run(self):
        selector = selectors.DefaultSelector()
        _ = selector.register(self.fd, selectors.EVENT_READ)

        self._last_report_time = time.monotonic()

        while not self.stop:
            events = selector.select(timeout=1)

            if events:
                self._read_and_dispatch()

            self._tick()

    def _tick(self):
        current_time = time.monotonic()
        if self.state.position_auto_report_interval != 0:  # noqa: SIM102
            if current_time - self._last_report_time > self.state.position_auto_report_interval:
                self.cmd_report_position(ok=False)
                self._last_report_time = current_time

    def _read_and_dispatch(self):
        line = self._readline().strip()
        self._gcode_log.info(f"{line}", icon="🡰")

        try:
            cmd = gcode.parse(line)
        except ValueError as err:
            logging.exception("Invalid gcode.", err=err)
            self._reply(f'Unknown command: "{line}"', ok=True)
            return

        if cmd is None or not cmd.cmd:
            self._reply(ok=True)
            return

        match cmd.cmd:
            case "M115":
                self.cmd_firmware_info(cmd)
            case "G0" | "G1":
                self.cmd_linear_move(cmd)
            case "G21":
                # Millimeter units
                self._reply(ok=True)
            case "G28":
                self.cmd_auto_home(cmd)
            case "G90":
                self.cmd_absolute_positioning(cmd)
            case "G91":
                self.cmd_relative_positioning(cmd)
            case "M17":
                self.cmd_enable_steppers(cmd)
            case "M18":
                self.cmd_disable_steppers(cmd)
            case "M85":
                # Inactivity timeout
                self._reply(ok=True)
            case "M106":
                self.cmd_enable_fans(cmd)
            case "M107":
                self.cmd_disable_fans(cmd)
            case "M113":
                self.cmd_host_keepalive(cmd)
            case "M114":
                self.cmd_report_position(cmd)
            case "M115":
                self.cmd_firmware_info(cmd)
            case "M122":
                self.cmd_tmc_info(cmd)
            case "M150":
                self.cmd_set_leds(cmd)
            case "M154":
                self.cmd_position_auto_report(cmd)
            case "M260":
                self.cmd_i2c_send(cmd)
            case "M261":
                self.cmd_i2c_request(cmd)
            case "M485":
                self.cmd_rs485(cmd)
            case "SIMULATE_ERROR":
                self._reply("error:This is a simulated error")
            case "SIMULATE_BUSY":
                for n in range(3):
                    time.sleep(self.state.keepalive)
                    self._reply(f"busy: waiting {self.state.keepalive:.2f}s {n + 1}/3")
                self._reply(ok=True)
            case "SIMULATE_PRESSURE":
                which = cmd.string("which")
                value = cmd.int("value")
                if which == "left":
                    self.state.left_pressure = value
                    logging.success(f"Set left pressure to {value}")
                else:
                    self.state.right_pressure = value
                    logging.success(f"Set right pressure to {value}")
                self._reply(ok=True)
            case "REMOVE_FEEDER":
                which = cmd.int("which")
                self.photon.feeders[which].present = False
                logging.success(f"Removed feeder {which}")
                self._reply(ok=True)
            case "REMOVE_ALL_FEEDERS":
                for feeder in self.photon.feeders:
                    feeder.present = False
                logging.success("Removed all feeders")
                self._reply(ok=True)
            case "ADD_FEEDER":
                which = cmd.int("which")
                self.photon.feeders[which].present = True
                logging.success(f"Added feeder {which}")
                self._reply(ok=True)
            case "ADD_ALL_FEEDERS":
                for feeder in self.photon.feeders:
                    feeder.present = True
                logging.success("Added all feeders")
                self._reply(ok=True)
            case "START_FEEDER_FLOOR_PROGRAMMING":
                self.photon.start_floor_programming()
                self._reply(ok=True)
                logging.success("Started floor programming")
            case "STOP_FEEDER_FLOOR_PROGRAMMING":
                self.photon.stop_floor_programming()
                self._reply(ok=True)
                logging.success("Stopped floor programming")
            case _:
                logging.warning("Unknown command.")
                self._reply(f'Unknown command: "{line}"', ok=True)

    def cmd_linear_move(self, cmd: gcode.Command):
        s = self.state
        if s.position_mode == "absolute":
            s.x_axis = cmd.decimal("X", s.x_axis)
            s.y_axis = cmd.decimal("Y", s.y_axis)
            s.z_axis = cmd.decimal("Z", s.z_axis)
            s.a_axis = cmd.decimal("A", s.a_axis)
            s.b_axis = cmd.decimal("B", s.b_axis)
        else:
            s.x_axis += cmd.decimal("X", Decimal(0))
            s.y_axis += cmd.decimal("Y", Decimal(0))
            s.z_axis += cmd.decimal("Z", Decimal(0))
            s.a_axis += cmd.decimal("A", Decimal(0))
            s.b_axis += cmd.decimal("B", Decimal(0))

        logging.success(
            f"Moved axes to X:{s.x_axis:0.2f} Y:{s.y_axis:0.2f} Z:{s.z_axis:0.2f} A:{s.a_axis:0.2f} B:{s.b_axis:0.2f}"
        )
        self._reply(ok=True)

    def cmd_auto_home(self, cmd: gcode.Command):
        s = self.state

        if "X" in cmd:
            s.x_axis = Decimal(0)
        if "Y" in cmd:
            s.y_axis = Decimal(0)
        if "Z" in cmd:
            s.z_axis = Decimal(0)

        logging.success(f"Homed, axes now at X:{s.x_axis:0.2f} Y:{s.y_axis:0.2f} Z:{s.z_axis:0.2f}")
        self._reply(ok=True)

    def cmd_absolute_positioning(self, cmd: gcode.Command):
        self.state.position_mode = "absolute"
        self._reply(ok=True)

    def cmd_relative_positioning(self, cmd: gcode.Command):
        self.state.position_mode = "relative"
        self._reply(ok=True)

    def cmd_report_position(self, cmd: gcode.Command | None = None, *, ok: bool = True):
        s = self.state
        self._reply(f"X:{s.x_axis:0.3f} Y:{s.y_axis:0.3f} Z:{s.z_axis:0.3f} A:{s.a_axis:0.2f} B:{s.b_axis:0.2f}", ok=ok)

    def cmd_position_auto_report(self, cmd: gcode.Command):
        self.state.position_auto_report_interval = cmd.float("S", 0)
        self._reply(ok=True)

    def cmd_disable_steppers(self, cmd: gcode.Command):
        self.state.steppers_enabled = False
        logging.success("Steppers disabled")
        self._reply(ok=True)

    def cmd_enable_steppers(self, cmd: gcode.Command):
        self.state.steppers_enabled = True
        logging.success("Steppers enabled")
        self._reply(ok=True)

    def cmd_enable_fans(self, cmd: gcode.Command):
        s = self.state
        which = cmd.int("P", 0)

        match which:
            case 0:
                logging.success("Turned on left pump")
                s.left_pump = True
            case 1:
                logging.success("Turned on left valve")
                s.left_valve = True
            case 2:
                logging.success("Turned on right pump")
                s.right_pump = True
            case 3:
                logging.success("Turned on right valve")
                s.right_valve = True
            case _:
                pass

        self._reply(ok=True)

    def cmd_disable_fans(self, cmd: gcode.Command):
        s = self.state
        which = cmd.int("P", 0)

        match which:
            case 0:
                logging.success("Turned off left pump")
                s.left_pump = False
            case 1:
                logging.success("Turned off left valve")
                s.left_valve = False
            case 2:
                logging.success("Turned off right pump")
                s.right_pump = False
            case 3:
                logging.success("Turned off right valve")
                s.right_valve = False
            case _:
                pass

        self._reply(ok=True)

    def cmd_firmware_info(self, cmd: gcode.Command):
        self._reply("FIRMWARE_NAME:Marlin 1.1.0 (Github) PROTOCOL_VERSION:1.0 MACHINE_TYPE:RepRap", ok=True)

    def cmd_tmc_info(self, cmd: gcode.Command):
        self._reply("This is where TMC info would be.", ok=True)

    def cmd_host_keepalive(self, cmd: gcode.Command):
        self.state.keepalive = cmd.float("s", self.state.keepalive)
        self._reply(ok=True)

    def cmd_set_leds(self, cmd: gcode.Command):
        r = cmd.int("R", 0)
        g = cmd.int("U", 0)
        b = cmd.int("B", 0)
        p = cmd.int("P", 0)
        s = cmd.int("S", 0)

        if s == 0:
            self.state.bottom_leds = (r, g, b, p)
        else:
            self.state.top_leds = (r, g, b, p)

        logging.success(f"Set LEDs to #{r:02x}{g:02x}{b:02x} / {p:02x}")
        self._reply(ok=True)

    def cmd_i2c_send(self, cmd: gcode.Command):
        # https://marlinfw.org/docs/gcode/M260.html

        if "R" in cmd:
            self.state.i2c_buf.clear()

        if "A" in cmd:
            self.state.i2c_addr = cmd.int("A")

        if "B" in cmd:
            self.state.i2c_buf.append(cmd.int("B"))

        if "S" in cmd:
            logging.success(f"I2C send to 0x{self.state.i2c_addr:02x}: {self.state.i2c_buf.hex(" ")}")
            self.dispatch_i2c(self.state.i2c_addr, self.state.i2c_buf)
            self.state.i2c_buf.clear()

        self._reply(ok=True)

    def dispatch_i2c(self, addr: int, data: bytes):
        match addr:
            # i2c MUX
            case 0x70:
                self.state.i2c_mux = data[0]
                logging.success(f"Set I2C mux to 0x{data[0]:02x}")

            # pressure sensor
            case 0x6D:
                which = "left" if self.state.i2c_mux == 1 else "right"
                pressure = self.state.left_pressure if which == "left" else self.state.right_pressure
                reg = data[0]
                match reg:
                    # Command register
                    case 0x30:
                        cmd = data[1]
                        if cmd != 0b1010:
                            logging.warning(f"Invalid command for pressure sensor: 0x{cmd:02x}")
                        else:
                            logging.info(f"Pressure sensor conversion started for {which}")
                    # Value registers
                    case 0x06:
                        resp = (pressure >> 16) & 0xFF
                        self.state.next_i2c_reply = bytes([resp])
                    case 0x07:
                        resp = (pressure >> 8) & 0xFF
                        self.state.next_i2c_reply = bytes([resp])
                    case 0x08:
                        resp = (pressure) & 0xFF
                        self.state.next_i2c_reply = bytes([resp])
                    case _:
                        logging.warning(f"Invalid register for pressure sensor 0x{reg:02x}")
            case _:
                logging.warning(f"No I2C device at address 0x{addr:02x}")

    def cmd_i2c_request(self, cmd: gcode.Command):
        # https://marlinfw.org/docs/gcode/M261.html
        # https://github.com/MarlinFirmware/Marlin/blob/9e879a5b1f801e7572e7948be38a6dad16ad35d8/Marlin/src/gcode/feature/i2c/M260_M261.cpp
        # https://github.com/MarlinFirmware/Marlin/blob/9e879a5b1f801e7572e7948be38a6dad16ad35d8/Marlin/src/feature/twibus.cpp#L100
        # Note that Marlin doesn't show an error if i2c fails, it just says "ok".

        addr = cmd.int("A")
        count = cmd.int("B")
        style = cmd.int("S", 0)

        if style != 1:
            logging.warning(f"Ignoring unsupported I2C output style {style}")

        reply = self.state.next_i2c_reply

        if reply is None:
            logging.error("There's no I2C data!")
            self._reply(ok=True)
            return

        if len(reply) != count:
            logging.error(f"I2C reply isn't the expected length, expected {count}, have {len(reply)}")
            self._reply(ok=True)
            return

        logging.success(f"I2C read from 0x{addr:0x}: {len(reply)} bytes")

        self._reply(f"echo:i2c-reply: from:{addr} bytes:{len(reply)} data:{reply.hex(" ")}", ok=True)

    def cmd_rs485(self, cmd: gcode.Command):
        # See: https://github.com/MarlinFirmware/Marlin/pull/25680#issuecomment-2102867388 for possible responses
        if not cmd.message:
            return self._reply("Error:No packet", ok=True)

        reply = self.photon.dispatch(bytes.fromhex(cmd.message))

        if reply:
            return self._reply(f"rs485-reply: {reply.hex()}", ok=True)

        return self._reply("rs485-reply: TIMEOUT", ok=True)


# All UUIDs for simulated feeders are "FEEDFACE00000000000000XX" where XX is the floor address.
SIMULATED_FEEDER_UUID_PREFIX = [0xFE, 0xED, 0xFA, 0xCE, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00]
# Except the one used for simulating feeder floor programming, which has the special
# UUID "0DDBA1100000000000000CA7"
UNPROGRAMMED_FLOOR_FEEDER_UUID = bytes([0x0D, 0xDB, 0xA1, 0x10, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0xA7])


@dataclass
class PhotonFeederState:
    addr: int
    present: bool = True
    initialized: bool = False
    protocol_version: int = 1
    feeding: bool = False
    distance_fed: int = 0
    _uuid = None

    @property
    def uuid(self) -> bytes:
        if self._uuid is not None:
            return self._uuid
        return bytes([*SIMULATED_FEEDER_UUID_PREFIX, self.addr])

    @uuid.setter
    def uuid(self, val: bytes):
        self._uuid = val


class PhotonSimulator:
    feeders: list[PhotonFeederState]
    allow_floor_programming: bool

    def __init__(self):
        super().__init__()
        self._log = logging.bind(prefix="photon")
        self.allow_floor_programming = False
        self.feeders = []
        self.reset()

    def reset(self):
        # Note: there are 51 total feeders in this array, but the zeroth feeder isn't
        # accessible via rs485 since address 0 is reserved by the host. It's easier to
        # just make an array of 51 items than constantly adjust the address. :)
        self.feeders[:] = [PhotonFeederState(n) for n in range(51)]

    def start_floor_programming(self):
        # Simulate the process of programming feeder floor addresses. In this
        # process, the user is instructed to *remove* all feeders from the
        # machine and then connect a *single* feeder to the floor they wish
        # to program.
        #
        # For the simulator, it just removes all the feeders and sets an
        # internal flag that lets dispatch() reply to the broadcast for
        # uninitialized feeders.
        #
        # This can be called using the START_FEEDER_FLOOR_PROGRAMMING extended
        # command.
        self.reset()

        for feeder in self.feeders:
            feeder.present = False

        self.allow_floor_programming = True

    def stop_floor_programming(self):
        self.allow_floor_programming = False

    def dispatch(self, packet: bytes) -> bytes | None:
        command = packets.Command.decode(packet)

        resp = None

        match command:
            case packets.GetFeederUUIDCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None

                resp = packets.GetFeederUUIDResponse(
                    uuid=feeder.uuid,
                )

            case packets.GetProtocolVersionCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None

                resp = packets.GetProtocolVersionResponse(
                    version=feeder.protocol_version,
                )

            case packets.InitializeFeederCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None
                if command.uuid != feeder.uuid:
                    self._log.warning(f"uuid mismatch for feeder at {command.to_addr}")
                    return None

                feeder.initialized = True

                resp = packets.InitializeFeederResponse(
                    uuid=command.uuid,
                )

                self._log.success(f"initialized feeder at {command.to_addr}")

            case packets.IdentifyFeederCommand() | packets.GetFeederAddressCommand():
                addr = command.uuid[-1]
                feeder = self.feeders[addr]
                if not feeder.present:
                    self._log.info(f"no feeder with uuid {command.uuid.hex()}")
                    return None

                resp = packets.Response(
                    from_addr=addr,
                )

            case packets.MoveFowardCommand() | packets.MoveBackwardCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None

                if not feeder.initialized:
                    self._log.warning(f"feeder {command.to_addr} is not initialized, can't feed")
                    resp = packets.MoveResponse(status=packets.ResponseStatus.UNINITIALIZED_FEEDER)

                elif feeder.feeding:
                    # Note: the feeder firmware doesn't currently behave this way.
                    self._log.warning(f"feeder {command.to_addr} is still feeding")
                    resp = packets.MoveResponse(status=packets.ResponseStatus.FEEDING_IN_PROGRESS)

                else:
                    feeder.feeding = True
                    if isinstance(command, packets.MoveFowardCommand):
                        feeder.distance_fed += command.distance
                    else:
                        feeder.distance_fed -= command.distance

                    resp = packets.MoveResponse(
                        expected_time=64,
                    )

                    self._log.success(
                        f"moved feeder {command.to_addr} {command.distance} units to {feeder.distance_fed}"
                    )

            case packets.MoveStatusCommand():
                feeder = self.feeders[command.to_addr]
                if not feeder.present:
                    self._log.info(f"no feeder at {command.to_addr}")
                    return None

                feeder.feeding = False
                resp = packets.Response(status=packets.ResponseStatus.OK)

            case packets.FindUninitializedFeedersCommand():
                if not self.allow_floor_programming:
                    self._log.error(
                        "tried to find programming feeder, but START_FEEDER_FLOOR_PROGRAMMING has not been sent!"
                    )
                    return None

                resp = packets.GetFeederUUIDResponse(
                    status=packets.ResponseStatus.OK,
                    uuid=UNPROGRAMMED_FLOOR_FEEDER_UUID,
                )

            case packets.ProgramFeederFloorAddressCommand():
                if command.uuid != UNPROGRAMMED_FLOOR_FEEDER_UUID:
                    self._log.error(
                        f"attempted to program the floor with feeder {command.uuid.hex()}, which isn't special feeder uuid!"
                    )
                    resp = packets.Response(status=packets.ResponseStatus.WRONG_FEEDER_ID)

                elif not self.allow_floor_programming:
                    self._log.error("attempted to program floor, but START_FEEDER_FLOOR_PROGRAMMING has not been sent!")
                    resp = packets.Response(status=packets.ResponseStatus.FAIL)

                else:
                    feeder = self.feeders[command.addr]

                    feeder.uuid = command.uuid
                    feeder.present = True

                    self._log.success(f"programmed feeder floor address as {command.addr}")

                    resp = packets.Response(
                        from_addr=command.addr,
                    )

            case _:
                pass

        if resp is not None:
            resp.from_addr = resp.from_addr if resp.from_addr else command.to_addr
            resp.to_addr = command.from_addr
            resp.packet_id = command.packet_id
            resp.status = resp.status if resp.status else packets.ResponseStatus.OK
            return resp.pack()

        return None


def _main():
    server_fd, client_fd = pty.openpty()
    client_fn = os.ttyname(client_fd)

    logging.success(f"Simulator listening on {client_fn}")

    simulator = LumenSimulator(fd=server_fd)

    try:
        simulator.run()
    except KeyboardInterrupt:
        logging.info("Interrupted, shutting down.")

    os.close(server_fd)


if __name__ == "__main__":
    _main()
