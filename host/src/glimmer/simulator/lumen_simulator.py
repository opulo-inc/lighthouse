# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Lumen motherboard simulator used for testing and such.
"""

import os
import selectors
import time
from collections.abc import ByteString
from copy import copy
from dataclasses import dataclass, field
from typing import Literal

from glimmer.common import logging
from glimmer.common.geometry import Angle, BBox3D, CameraPose, ImageSize, Matrix3, TupleXY, TupleXYR, Vec2D
from glimmer.machineio import gcode

from .photon_simulator import PhotonSimulator

type LightRGBA = tuple[int, int, int, int]


@dataclass
class LumenSimulatorState:
    # GCode-level state
    x_axis: float = 0
    y_axis: float = 0
    z_axis: float = 0
    a_axis: float = 0
    b_axis: float = 0

    x_limits: TupleXY = (0, 433)  # Marlin: X_MIN_POS, X_MAX_POS
    y_limits: TupleXY = (0, 487)  # Marlin: Y_MIN_POS, Y_MAX_POS
    z_limits: TupleXY = (0, 63)  # Marlin: Z_MIN_POS, Z_MAX_POS

    position_mode: Literal["absolute"] | Literal["relative"] = "absolute"
    position_auto_report_interval: float = 0
    steppers_enabled: bool = True
    acceleration: float = 1000
    retract_acceleration: float = 3000
    travel_acceleration: float = 3000

    i2c_addr: int = 0
    i2c_buf: bytearray = field(default_factory=bytearray)
    i2c_count: int = 0
    i2c_mux: int = 0x0
    next_i2c_reply: bytes | None = None
    keepalive: float = 2

    # Peripheral state
    top_leds: LightRGBA = (0, 0, 0, 0)
    bottom_leds: LightRGBA = (0, 0, 0, 0)
    left_pump: bool = False
    right_pump: bool = False
    left_valve: bool = False
    right_valve: bool = False
    left_pressure: int = 0
    right_pressure: int = 0

    # Nozzle/part config & state, mostly used by the visualizer.
    # offset from top camera to nozzle, same as NozzleSettings.offset
    left_offset: TupleXY = (-20, -70)
    right_offset: TupleXY = (20, -70)
    left_runout_circle: TupleXYR = (0, 0, 0)
    right_runout_circle: TupleXYR = (0, 0, 0)
    left_runout_phase: float = 0
    right_runout_phase: float = 0
    left_part: str | None = None
    right_part: str | None = None
    left_pick_offset: TupleXY = (0, 0)
    right_pick_offset: TupleXY = (0, 0)
    left_pick_rotation: float = 0
    right_pick_rotation: float = 0

    # Camera config & state, mostly used by the visualizer.
    bottom_camera_position: TupleXY = (200, 150)
    bottom_camera_image_size: ImageSize = (1280, 720)
    bottom_camera_pixels_per_mm: float = 31
    top_camera_image_size: ImageSize = (1280, 720)
    top_camera_pixels_per_mm: float = 77

    # Other config, mostly used by the visualizer.
    datum_board_position: TupleXY = (200, 200)
    nozzle_mark_circle: TupleXYR | None = None

    def limits_bbox(self) -> BBox3D:
        x0, x1 = self.x_limits
        y0, y1 = self.y_limits
        z0, z1 = self.z_limits
        return BBox3D((x0, y0, z0), (x1, y1, z1))

    def xy(self) -> Vec2D:
        return Vec2D(self.x_axis, self.y_axis)

    def left_position(self) -> Vec2D:
        return self.xy() + self.left_offset

    def left_rotation(self) -> Angle:
        return Angle(degrees=self.a_axis)

    def right_position(self) -> Vec2D:
        return self.xy() + self.right_offset

    def right_rotation(self) -> Angle:
        return Angle(degrees=self.b_axis)

    def safe_z(self) -> float:
        return sum(self.z_limits) / 2

    def left_runout(self) -> Vec2D:
        return self._calculate_runout(
            circle=self.left_runout_circle,
            phase=self.left_runout_phase,
            rotation=self.left_rotation(),
        )

    def right_runout(self):
        return self._calculate_runout(
            circle=self.left_runout_circle,
            phase=self.left_runout_phase,
            rotation=self.right_rotation(),
        )

    def _calculate_runout(self, *, circle: TupleXYR, phase: float, rotation: Angle):
        # nozzle runout causes the tip of the nozzle to appear displaced from the nozzle's position. this is
        # represented by a circle and a phase- for example, runout=(0, 0, 1) and phase=0 would cause the tip to appear
        # (+1, +0) from the nozzle position when the nozzle is at 0 deg rotation. Changing the phase to 90
        x, y, r = circle
        center = Vec2D(x, y)
        total_rotation = rotation.degrees + phase

        runout = center + Vec2D(r, 0).rotate(Angle(degrees=total_rotation))
        return runout

    def left_part_transform(self) -> Matrix3:
        return self._calculate_part_transform(
            nozzle_position=self.left_position(),
            nozzle_runout=self.left_runout(),
            nozzle_rotation=self.a_axis,
            pick_offset=Vec2D(*self.left_pick_offset),
            pick_rotation=self.left_pick_rotation,
        )

    def right_part_transform(self) -> Matrix3:
        return self._calculate_part_transform(
            nozzle_position=self.right_position(),
            nozzle_runout=self.right_runout(),
            nozzle_rotation=self.b_axis,
            pick_offset=Vec2D(*self.right_pick_offset),
            pick_rotation=self.right_pick_rotation,
        )

    def _calculate_part_transform(
        self,
        *,
        nozzle_position: Vec2D,
        nozzle_runout: Vec2D,
        nozzle_rotation: float,
        pick_offset: Vec2D,
        pick_rotation: float,
    ) -> Matrix3:
        return (
            Matrix3.create_identity()
            .translate(nozzle_position + nozzle_runout)
            .rotate(nozzle_rotation)
            .rotate(pick_rotation)
            .translate(-pick_offset)
        )

    def top_camera_pose(self):
        return CameraPose.create_from_known_properties(
            position=(self.x_axis, self.y_axis),
            image_size=self.top_camera_image_size,
            pixels_per_mm=self.top_camera_pixels_per_mm,
            flip_y=True,
        )

    def bottom_camera_pose(self):
        return CameraPose.create_from_known_properties(
            position=self.bottom_camera_position,
            image_size=self.bottom_camera_image_size,
            pixels_per_mm=self.bottom_camera_pixels_per_mm,
            flip_y=True,
        )


class LumenSimulator:
    def __init__(self, *, fd: int):
        super().__init__()
        self.fd = fd
        self.state = LumenSimulatorState()
        self.stop = False
        self.photon = PhotonSimulator()
        self.record = False
        self.history: list[LumenSimulatorState] = [copy(self.state)]
        self._gcode_log = logging.bind(prefix="gcode")
        self._last_report_time = 0

    def reset(self):
        self.state = LumenSimulatorState()
        self.history = [copy(self.state)]
        self.photon.reset()

    def _writeln(self, line: str):
        __tracebackhide__ = True
        self._gcode_log.debug(line, icon="🡲")
        _ = os.write(self.fd, f"{line}\n".encode("utf-8"))  # noqa: UP012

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
        for _ in self.run_generator():
            pass

    def run_generator(self):
        selector = selectors.DefaultSelector()
        _ = selector.register(self.fd, selectors.EVENT_READ)

        self._last_report_time = time.monotonic()

        while not self.stop:
            events = selector.select(timeout=1.0)

            if events:
                self._read_and_dispatch()
                yield True
            else:
                yield False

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
            case "M204":
                self.cmd_set_acceleration(cmd)
            case "M260":
                self.cmd_i2c_send(cmd)
            case "M261":
                self.cmd_i2c_request(cmd)
            case "M400":
                # Finish moves.
                self._reply(ok=True)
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

        if self.record and self.state != self.history[-1]:
            self.history.append(copy(self.state))

    def cmd_linear_move(self, cmd: gcode.Command):
        s = self.state
        if s.position_mode == "absolute":
            s.x_axis = cmd.float("X", s.x_axis)
            s.y_axis = cmd.float("Y", s.y_axis)
            s.z_axis = cmd.float("Z", s.z_axis)
            s.a_axis = cmd.float("A", s.a_axis)
            s.b_axis = cmd.float("B", s.b_axis)
        else:
            s.x_axis += cmd.float("X", 0)
            s.y_axis += cmd.float("Y", 0)
            s.z_axis += cmd.float("Z", 0)
            s.a_axis += cmd.float("A", 0)
            s.b_axis += cmd.float("B", 0)

        logging.success(
            f"Moved axes to X:{s.x_axis:0.2f} Y:{s.y_axis:0.2f} Z:{s.z_axis:0.2f} A:{s.a_axis:0.2f} B:{s.b_axis:0.2f}"
        )
        self._reply(ok=True)

    def cmd_auto_home(self, cmd: gcode.Command):
        s = self.state

        if "X" in cmd:
            s.x_axis = 0
        if "Y" in cmd:
            s.y_axis = 0
        if "Z" in cmd:
            s.z_axis = 0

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

    def cmd_set_acceleration(self, cmd: gcode.Command):
        s = self.state

        s.acceleration = cmd.float("P", s.acceleration)
        s.retract_acceleration = cmd.float("R", s.acceleration)
        s.travel_acceleration = cmd.float("T", s.acceleration)

        self._reply(
            f"M204 P{s.acceleration:0.2f} R{s.retract_acceleration:0.2f} T:{s.travel_acceleration:0.2f}", ok=True
        )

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
            logging.success(f"I2C send to 0x{self.state.i2c_addr:02x}: {self.state.i2c_buf.hex(' ')}")
            self.dispatch_i2c(self.state.i2c_addr, self.state.i2c_buf)
            self.state.i2c_buf.clear()

        self._reply(ok=True)

    def dispatch_i2c(self, addr: int, data: ByteString):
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

        self._reply(f"echo:i2c-reply: from:{addr} bytes:{len(reply)} data:{reply.hex(' ')}", ok=True)

    def cmd_rs485(self, cmd: gcode.Command):
        # See: https://github.com/MarlinFirmware/Marlin/pull/25680#issuecomment-2102867388 for possible responses
        if not cmd.message:
            return self._reply("Error:No packet", ok=True)

        reply = self.photon.dispatch(bytes.fromhex(cmd.message))

        if reply:
            return self._reply(f"rs485-reply: {reply.hex()}", ok=True)

        return self._reply("rs485-reply: TIMEOUT", ok=True)
