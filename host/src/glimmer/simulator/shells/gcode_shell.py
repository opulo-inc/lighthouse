# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, cast

import numpy as np
from loglady import Logger

from glimmer.common import format_units, logging
from glimmer.common.geometry.vec2 import Vec2
from glimmer.machineio import gcode
from glimmer.simulator.models import Lumen, PartDefinition, Photon
from glimmer.simulator.models.photon import LastFeedStatus
from glimmer.simulator.simulator import Simulator

from .configfile_shell import load_config


@dataclass(kw_only=True)
class GCodeShell:
    """This shell lets us use GCode to control the simulator.

    On its own it can execute lines of GCode using `execute()`. To wire it up to a serial port see `GCodeSerialShell`
    and `VirtualSerialShell`.
    """

    simulator: Simulator

    # GCode / Marlin state
    position_mode: Literal["absolute", "relative"] = "absolute"
    position_auto_report_interval: float = 0
    steppers_enabled: bool = True
    acceleration: float = 1000
    retract_acceleration: float = 3000
    travel_acceleration: float = 3000
    keepalive: float = 2

    # Lumen-specific state
    i2c_mux: int = 0

    # Simulation-specific state
    # TODO: This can grow unbounded, it might be worth considering using a deque here.
    gcode_history: list[gcode.Command] = field(default_factory=list)
    killed: bool = False

    # Simulation controls
    next_error: str | None = None
    delay_enabled: bool = False
    reply_delay: float = 0
    move_delay_per_mm: float = 0
    move_delay_per_deg: float = 0

    # Internals
    _last_report_time = 0
    _replies: list[str] = field(repr=False, init=False, default_factory=list)
    _i2c: _MarlinI2C = field(repr=False, init=False, default_factory=lambda: _MarlinI2C())  # noqa: PLW0108 - lambda to avoid circular reference
    _log: Logger = field(repr=False, init=False, default_factory=lambda: logging.named("simulator.gcode"))

    @property
    def lumen(self) -> Lumen:
        return self.simulator.lumen

    @property
    def photon(self) -> Photon:
        return self.lumen.photon

    def _writeln(self, line: str):
        __tracebackhide__ = True
        self._log.debug(line, icon="🡲")
        self._replies.append(f"{line}\n")

    def _reply(self, resp: str = "", *, ok: bool = False):
        __tracebackhide__ = True
        if resp:
            self._writeln(f"{resp}")
        if ok:
            self._writeln("ok")

    def _get_replies(self):
        replies = self._replies.copy()
        self._replies.clear()
        return replies

    def execute(self, line: str) -> list[str]:
        try:
            self._dispatch_line(line)
            replies = self._get_replies()
        except Exception as err:
            self._log.exception("unexpected error while executing gcode", line=line, err=err)
            raise
        else:
            self.delay(self.reply_delay)
            return replies

    def tick(self):
        current_time = time.monotonic()
        if self.position_auto_report_interval != 0:  # noqa: SIM102
            if current_time - self._last_report_time > self.position_auto_report_interval:
                self.cmd_report_position(ok=False)
                self._last_report_time = current_time
        return self._get_replies()

    def delay(self, seconds: float):
        if not self.delay_enabled or seconds <= 0:
            return
        self._log.debug(f"delaying {format_units.seconds(seconds)}")
        time.sleep(seconds)

    def _dispatch_line(self, line: str):
        self._log.info(f"{line}", icon="🡰")

        if self.killed:
            self._log.warning("killed, not responding to new commands")
            self._reply("Error:Printer halted. kill() called!")
            return

        if self.next_error:
            self._log.info("next error is set, replying with error")
            self._reply(f"Error:{self.next_error}", ok=True)
            self.next_error = None
            return

        try:
            cmd = gcode.parse(line)
        except ValueError as err:
            self._log.error("Invalid gcode.", err=err)
            self._reply(f'Unknown command: "{line}"', ok=True)
            return

        if cmd is None or not cmd.cmd:
            self._reply(ok=True)
            return

        match cmd.cmd:
            # Standard Marlin-flavored GCode commands

            case "M115":
                self.cmd_firmware_info(cmd)
            case "G0" | "G1":
                self.cmd_linear_move(cmd)
            case "G21":
                # Millimeter units
                self._reply(ok=True)
            case "G28" | "G28.1" | "G28.2" | "G28.3":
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
            case "M105":
                self.cmd_report_temperatures(cmd)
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
            case "M204":
                self.cmd_set_acceleration(cmd)
            case "M260":
                self.cmd_i2c_send(cmd)
            case "M261":
                self.cmd_i2c_request(cmd)
            case "M400":
                # Finish moves.
                self._reply(ok=True)

            # Extended Marlin commands

            case "M485":
                self.cmd_rs485(cmd)

            # Special, simulator-specific commands

            case "SIMULATE_BUSY":
                for n in range(3):
                    time.sleep(self.keepalive)
                    self._reply(f"busy: waiting {self.keepalive:.2f}s {n + 1}/3")
                self._reply(ok=True)

            case "SIMULATE_ERROR":
                message = cmd.string("message", "Simulated error")
                self.next_error = message
                self._log.success("The next command will fail", error=message)
                self._reply(ok=True)

            case "SIMULATE_ERROR_MSG":
                ok = cmd.bool("ok", True)
                self._reply("Error:Simulated error", ok=ok)

            case "SIMULATE_KILL":
                self._log.warning("Killed, all commands from here on out will error! This is non-recoverable!")
                self.killed = True
                self._reply(ok=True)

            case "SIMULATE_KILL_MSG":
                self._reply("Error:Printer halted. kill() called!")

            # Enable and set delays
            case "ENABLE_DELAY":
                self.delay_enabled = True
                self._reply(ok=True)

            case "DISABLE_DELAY":
                self.delay_enabled = False
                self._reply(ok=True)

            case "SET_REPLY_DELAY":
                seconds = cmd.float("seconds", 0)
                self.reply_delay = seconds
                self._log.success(f"Set reply delay to {format_units.seconds(seconds)}")
                self._reply(ok=True)

            case "SET_MOVE_DELAY":
                seconds = cmd.float("seconds", 0)
                seconds_per_mm = cmd.float("seconds_per_mm", seconds)
                seconds_per_deg = cmd.float("seconds_per_deg", seconds)
                self.move_delay_per_mm = seconds_per_mm
                self.move_delay_per_deg = seconds_per_deg
                self._log.success(
                    f"Set move delay to {format_units.seconds(seconds_per_mm)} / mm and {format_units.seconds(seconds_per_deg)} / degree"
                )
                self._reply(ok=True)

            # Reset simulator
            case "RESET_SIMULATOR":
                self.simulator.reset()
                self._log.success("Simulator reset")
                self._reply(ok=True)

            # Load config
            case "LOAD_SIMULATOR_CONFIG":
                path = cmd.string("path", "")
                reset = cmd.bool("reset", True)

                if not path:
                    self._reply("error:no path provided", ok=True)
                else:
                    self._log.info(f"loading config from {path}...")

                    config = load_config(self.simulator, path, reset_first=reset)
                    config.gcode.apply(self)

                    self._log.success(f"Loaded config from {path}")
                    self._reply(ok=True)

            # Pressure sensors
            case "SET_PRESSURE":
                addr = cmd.string("which")
                value = cmd.int("value")
                if addr == "left":
                    self.lumen.left_nozzle.set_pressure(value)
                    self._log.success(f"Set left pressure to {value}")
                else:
                    self.lumen.right_nozzle.set_pressure(value)
                    self._log.success(f"Set right pressure to {value}")
                self._reply(ok=True)

            case "GET_PRESSURE":
                addr = cmd.string("which")
                if addr == "left":
                    value = self.lumen.left_nozzle.pressure()
                else:
                    value = self.lumen.right_nozzle.pressure()

                self._reply(f"value={value}", ok=True)

            # Boards
            case "LIST_BOARDS":
                boards = self.lumen.boards
                params: dict[str, Any] = dict(count=len(boards))
                for name, board in boards.items():
                    params[f"board[{name}].definition"] = board.definition.name
                    params[f"board[{name}].position"] = board.position
                    params[f"board[{name}].rotation"] = board.rotation
                resp = gcode.encode_extended_params(**params)
                self._reply(resp, ok=True)

            case "ADD_BOARD":
                definition = cmd.string("definition")
                name = cmd.string("name", None)
                position = cmd.vec2("position", Vec2())
                rotation = cmd.angle("rotation", 0)

                board = self.lumen.add_board(definition=definition, name=name, position=position, rotation=rotation)
                self._log.success("Added board", board=board)

                resp = gcode.encode_extended_params(board=len(self.lumen.boards))
                self._reply(resp, ok=True)

            case "REMOVE_BOARD":
                name = cmd.string("name")
                self.lumen.remove_board(name)
                self._log.success("Removed board", board=name)
                self._reply(ok=True)

            case "REMOVE_ALL_BOARDS":
                self.lumen.boards.clear()
                self._log.success("Removed all boards")
                self._reply(ok=True)

            # Parts
            case "REMOVE_ALL_PARTS":
                self.lumen.parts.clear()
                self._log.success("Removed all parts")
                self._reply(ok=True)

            # Photon feeders
            case "PHOTON_RESET":
                self.photon.reset()
                self._reply(resp="photon reset", ok=True)

            case "PHOTON_SET_ALL_FEEDERS_PRESENT":
                present = cmd.bool("present", True)
                self.photon.set_all_feeders_present(present=present)
                self._log.success(f"Set all feeders present to {present}")
                self._reply(ok=True)

            case "PHOTON_GET_FEEDER":
                addr = cmd.int("addr", 1)
                feeder = self.photon.feeders[addr]
                part = feeder.part

                part = PartDefinition.create(part) if part is not None else None

                resp = gcode.encode_extended_params(
                    uuid=feeder.uuid.hex(),
                    addr=feeder.addr,
                    present=feeder.present,
                    initialized=feeder.initialized,
                    is_moving=feeder.is_moving,
                    tape_position=feeder.tape_position,
                    last_tape_position=feeder.last_tape_position,
                    pick_xyz=feeder.pick_xyz,
                    part_name=part.name if part else "",
                    part_width=part.width if part else "",
                    part_height=part.height if part else "",
                    part_thickness=part.thickness if part else "",
                    part_rotation_in_tape=feeder.part_rotation_in_tape,
                    tape_distance_needed_to_spawn_part=feeder.tape_distance_needed_to_spawn_part,
                )
                self._reply(resp=resp, ok=True)

            case "PHOTON_SET_FEEDER":
                addr = cmd.int("addr", 1)
                feeder = self.photon.feeders[addr]

                if "uuid" in cmd:
                    feeder.uuid = bytes.fromhex(cmd.string("uuid"))
                if "present" in cmd:
                    feeder.present = cmd.bool("present", True)
                if "initialized" in cmd:
                    feeder.initialized = cmd.bool("initialized", True)
                if "pick_xyz" in cmd:
                    feeder.pick_xyz = cmd.vec3("pick_xyz")
                if "rotation" in cmd:
                    feeder.rotation = cmd.angle("rotation")
                if "part_name" in cmd or "part" in cmd:
                    part_name = cmd.string("part_name", cmd.string("part", ""))
                    if part_name:
                        feeder.part = part_name
                    else:
                        feeder.part = None
                if "part_rotation_in_tape" in cmd:
                    feeder.part_rotation_in_tape = cmd.float("part_rotation_in_tape")
                if "tape_distance_needed_to_spawn_part" in cmd:
                    feeder.tape_distance_needed_to_spawn_part = cmd.int("tape_distance_needed_to_spawn_part")
                if "last_feed_status" in cmd:
                    feeder.last_feed_status = cast(LastFeedStatus, cmd.string("last_feed_status", "success"))

                self._log.success("Updated feeder", feeder=feeder)
                self._reply(ok=True)

            case "PHOTON_START_FLOOR_PROGRAMMING":
                self.photon.start_floor_programming()
                self._log.success("Started floor programming")
                self._reply(resp="programming=1", ok=True)

            case "PHOTON_STOP_FLOOR_PROGRAMMING":
                self.photon.stop_floor_programming()
                self._log.success("Stopped floor programming")
                self._reply(resp="programming=0", ok=True)

            # Unknown command
            case _:
                self._log.warning("Unknown command.")
                self._reply(f'Unknown command: "{line}"', ok=True)

        self.gcode_history.append(cmd)

    def cmd_linear_move(self, cmd: gcode.Command):
        s = self.lumen
        x, y, z, a, b = xyzab = s.xyzab()
        if self.position_mode == "absolute":
            x_ = cmd.float("X", x)
            y_ = cmd.float("Y", y)
            z_ = cmd.float("Z", z)
            a_ = cmd.float("A", a)
            b_ = cmd.float("B", b)
        else:
            x_ = x + cmd.float("X", 0)
            y_ = y + cmd.float("Y", 0)
            z_ = z + cmd.float("Z", 0)
            a_ = a + cmd.float("A", 0)
            b_ = b + cmd.float("B", 0)

        xyzab_ = (x_, y_, z_, a_, b_)

        delta = np.subtract(xyzab_, xyzab, dtype=float)
        distance_mm = float(np.linalg.norm(delta[:3], ord=2))
        distance_deg = float(np.linalg.norm(delta[3:], ord=2))
        delay_mm = distance_mm * self.move_delay_per_mm
        delay_deg = distance_deg * self.move_delay_per_deg
        delay = delay_mm + delay_deg

        self._log.info(
            "linear move",
            start=xyzab,
            end=xyzab_,
            distance_mm=distance_mm,
            distance_deg=distance_deg,
            delay_mm=delay_mm,
            delay_deg=delay_deg,
            delay=delay,
        )

        self.delay(delay)

        self.lumen.move_xyzab(xyzab_)

        x, y, z, a, b = xyzab = s.xyzab()
        self._log.success(f"Moved axes to X:{x:0.2f} Y:{y:0.2f} Z:{z:0.2f} A:{a:0.2f} B:{b:0.2f}")
        self._reply(ok=True)

    def cmd_auto_home(self, cmd: gcode.Command):
        s = self.lumen

        if "X" in cmd:
            s.move_home_x()
        if "Y" in cmd:
            s.move_home_y()
        if "Z" in cmd:
            s.move_home_z()
        if "A" in cmd:
            s.move_home_a()
        if "B" in cmd:
            s.move_home_b()

        if not cmd.params:
            s.move_home()

        x, y, z, a, b = s.xyzab()
        self._log.success(f"Homed, axes now at X:{x:0.2f} Y:{y:0.2f} Z:{z:0.2f} A:{a:0.2f} B:{b:0.2f}")
        self._reply(ok=True)

    def cmd_absolute_positioning(self, cmd: gcode.Command):
        self.position_mode = "absolute"
        self._reply(ok=True)

    def cmd_relative_positioning(self, cmd: gcode.Command):
        self.position_mode = "relative"
        self._reply(ok=True)

    def cmd_report_position(self, cmd: gcode.Command | None = None, *, ok: bool = True):
        s = self.lumen
        x, y, z, a, b = s.xyzab()
        self._reply(f"X:{x:0.3f} Y:{y:0.3f} Z:{z:0.3f} A:{a:0.2f} B:{b:0.2f}", ok=ok)

    def cmd_position_auto_report(self, cmd: gcode.Command):
        self.position_auto_report_interval = cmd.float("S", 0)
        self._reply(ok=True)

    def cmd_set_acceleration(self, cmd: gcode.Command):
        self.acceleration = cmd.float("P", self.acceleration)
        self.retract_acceleration = cmd.float("R", self.acceleration)
        self.travel_acceleration = cmd.float("T", self.acceleration)

        self._reply(
            f"M204 P{self.acceleration:0.2f} R{self.retract_acceleration:0.2f} T:{self.travel_acceleration:0.2f}",
            ok=True,
        )

    def cmd_disable_steppers(self, cmd: gcode.Command):
        self.steppers_enabled = False
        self._log.success("Steppers disabled")
        self._reply(ok=True)

    def cmd_enable_steppers(self, cmd: gcode.Command):
        self.steppers_enabled = True
        self._log.success("Steppers enabled")
        self._reply(ok=True)

    def cmd_report_temperatures(self, cmd: gcode.Command):
        self._reply(ok=True, resp="T:0 /0")

    def cmd_enable_fans(self, cmd: gcode.Command):
        s = self.lumen
        which = cmd.int("P", 0)

        match which:
            case 0:
                s.left_nozzle.enable_pump()
                self._log.success("Turned on left pump")
            case 1:
                s.left_nozzle.enable_valve()
                self._log.success("Turned on left valve")
            case 2:
                s.right_nozzle.enable_pump()
                self._log.success("Turned on right pump")
            case 3:
                s.right_nozzle.enable_valve()
                self._log.success("Turned on right valve")
            case _:
                pass

        self._reply(ok=True)

    def cmd_disable_fans(self, cmd: gcode.Command):
        s = self.lumen
        which = cmd.int("P", 0)

        match which:
            case 0:
                s.left_nozzle.disable_pump()
                self._log.success("Turned off left pump")
            case 1:
                s.left_nozzle.disable_valve()
                self._log.success("Turned off left valve")
            case 2:
                s.right_nozzle.disable_pump()
                self._log.success("Turned off right pump")
            case 3:
                s.right_nozzle.disable_valve()
                self._log.success("Turned off right valve")
            case _:
                pass

        self._reply(ok=True)

    def cmd_firmware_info(self, cmd: gcode.Command):
        self._reply("FIRMWARE_NAME:Marlin 1.1.0 (Github) PROTOCOL_VERSION:1.0 MACHINE_TYPE:RepRap", ok=True)

    def cmd_tmc_info(self, cmd: gcode.Command):
        self._reply("This is where TMC info would be.", ok=True)

    def cmd_host_keepalive(self, cmd: gcode.Command):
        self.keepalive = cmd.float("s", self.keepalive)
        self._reply(ok=True)

    def cmd_set_leds(self, cmd: gcode.Command):
        r = cmd.int("R", 0)
        g = cmd.int("U", 0)
        b = cmd.int("B", 0)
        p = cmd.int("P", 0)
        s = cmd.int("S", 0)

        rgba = (r, g, b, p)

        if s == 0:
            self.lumen.set_bottom_light(rgba)
        else:
            self.lumen.set_top_light(rgba)

        self._log.success(f"Set LEDs to #{r:02x}{g:02x}{b:02x} / {p:02x}")
        self._reply(ok=True)

    def cmd_i2c_send(self, cmd: gcode.Command):
        # https://marlinfw.org/docs/gcode/M260.html

        if "R" in cmd:
            self._i2c.clear()

        if "A" in cmd:
            self._i2c.set_addr(cmd.int("A"))

        if "B" in cmd:
            self._i2c.add_byte(cmd.int("B"))

        if "S" in cmd:
            self._log.success(f"I2C send to {self._i2c.format_packet()}")
            self._i2c.dispatch_packet(self.handle_i2c_packet)

        self._reply(ok=True)

    def handle_i2c_packet(self, addr: int, data: bytearray) -> bytes | None:
        s = self.lumen
        match addr:
            # i2c MUX
            case 0x70:
                self.i2c_mux = data[0]
                self._log.success(f"Set I2C mux to {self.i2c_mux:#02x}")

            # pressure sensor
            case 0x6D:
                which = "left" if self.i2c_mux == 1 else "right"
                nozzle = s.left_nozzle if which == "left" else s.right_nozzle
                pressure = nozzle.pressure()

                reg = data[0]
                match reg:
                    # Command register
                    case 0x30:
                        cmd = data[1]
                        if cmd != 0b1010:
                            self._log.warning(f"Invalid command for pressure sensor: {cmd:#02x}")
                        else:
                            self._log.info(f"Pressure sensor conversion started for {which}")
                    # Value registers
                    case 0x06:
                        resp = (pressure >> 16) & 0xFF
                        return bytes([resp])
                    case 0x07:
                        resp = (pressure >> 8) & 0xFF
                        return bytes([resp])
                    case 0x08:
                        resp = (pressure) & 0xFF
                        return bytes([resp])
                    case _:
                        self._log.warning(f"Invalid register for pressure sensor {reg:#02x}")
            case _:
                self._log.warning(f"No I2C device at address {addr:#02x}")

        return None

    def cmd_i2c_request(self, cmd: gcode.Command):
        # https://marlinfw.org/docs/gcode/M261.html
        # https://github.com/MarlinFirmware/Marlin/blob/9e879a5b1f801e7572e7948be38a6dad16ad35d8/Marlin/src/gcode/feature/i2c/M260_M261.cpp
        # https://github.com/MarlinFirmware/Marlin/blob/9e879a5b1f801e7572e7948be38a6dad16ad35d8/Marlin/src/feature/twibus.cpp#L100
        # Note that Marlin doesn't show an error if i2c fails, it just says "ok".

        addr = cmd.int("A")
        count = cmd.int("B")
        style = cmd.int("S", 0)

        if style != 1:
            self._log.warning(f"Ignoring unsupported I2C output style {style}")

        reply = self._i2c.read_packet()

        if reply is None:
            self._log.error("There's no I2C data!")
            self._reply(ok=True)
            return

        if len(reply) != count:
            self._log.error(f"I2C reply isn't the expected length, expected {count}, have {len(reply)}")
            self._reply(ok=True)
            return

        self._log.success(f"I2C read from {addr:#02x}: {len(reply)} bytes")

        self._reply(f"echo:i2c-reply: from:{addr} bytes:{len(reply)} data:{reply.hex(' ')}", ok=True)

    def cmd_rs485(self, cmd: gcode.Command):
        # See: https://github.com/MarlinFirmware/Marlin/pull/25680#issuecomment-2102867388 for possible responses
        if not cmd.message:
            return self._reply("Error:No packet", ok=True)

        reply = self.lumen.photon.dispatch_packet(bytes.fromhex(cmd.message))

        if reply:
            return self._reply(f"rs485-reply: {reply.hex()}", ok=True)

        return self._reply("rs485-reply: TIMEOUT", ok=True)


@dataclass(kw_only=True)
class _MarlinI2C:
    addr: int = 0
    buf: bytearray = field(default_factory=bytearray)
    count: int = 0
    mux: int = 0x0
    reply: bytes | None = None

    def set_addr(self, addr: int):
        self.addr = addr

    def clear(self):
        self.buf.clear()

    def add_byte(self, b: int):
        self.buf.append(b)

    def format_packet(self) -> str:
        return f"{self.addr:#02x}: {self.buf.hex(' ')}"

    def dispatch_packet(self, packet_handler: Callable[[int, bytearray], bytes | None]):
        addr, buf = self.addr, self.buf.copy()
        self.clear()
        self.reply = packet_handler(addr, buf)

    def read_packet(self) -> bytes | None:
        # NOTE: Currently doesn't do anything fancy in terms of validating the address or count.
        return self.reply
