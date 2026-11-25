# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""MotionController implementation for the Lumen control board."""

from typing import override

import pydantic

from glimmer.common import logging
from glimmer.common.geometry import BBox3, Vec2, Vec3
from glimmer.common.threading.promise import CancelledError

from . import gcode
from .backlash_compensation import NoBacklashCompensation, OneSidedBacklashCompensation
from .gcodeio import IGCodeIO
from .i2cio import II2CIO
from .motion_controller import AxisState, IMotionController, LightRGBA, MotionControllerState
from .motion_controller_helpers import StateHelper, VirtualAxis
from .pca9545a import PCA9545A
from .xgzp6857d import XGZP6857D

_PUMP_MAP = dict(left=0, right=2)
_VALVE_MAP = dict(left=1, right=3)
_PRESSURE_MAP = dict(left=0, right=1)
_LIGHT_MAP = dict(bottom=0, top=1)


class LumenMotionControllerSettings(pydantic.BaseModel):
    axes_limits: BBox3 = BBox3(Vec3(0, 0, 0), Vec3(433, 487, 63))
    apply_axis_limits: bool = True
    velocity_mm_s: float = 100
    acceleration_mm_s2: float = 1000
    safe_z: float = 63 / 2
    default_top_light: LightRGBA = (255, 255, 255, 255)
    default_bottom_light: LightRGBA = (255, 255, 255, 255)
    backlash_compensation: bool = True
    backlash_compensation_direction: Vec2 = Vec2(0.2, 0.2)


class LumenMotionController(IMotionController):
    def __init__(self, *, gcodeio: IGCodeIO, i2cio: II2CIO, settings: LumenMotionControllerSettings | None = None):
        super().__init__()

        self.settings = settings if settings is not None else LumenMotionControllerSettings()

        self._log = logging.named("motion")

        self._gcodeio = gcodeio
        self._i2cio = i2cio
        self._pressure_sensor = XGZP6857D(self._i2cio)
        self._sensor_mux = PCA9545A(self._i2cio)

        self._virtual_axes = [
            # For the Lumen, z_left and z_right are mapped to the single physical z axis. z_left is simply the same as
            # z, while z_right is "inverted" - when the left nozzle goes down, the right goes up and vice-versa.
            VirtualAxis(
                "z_left",
                "z",
                lambda position: position,
                lambda position: position,
            ),
            VirtualAxis(
                "z_right",
                "z",
                lambda position: self.settings.axes_limits.end.z - position,
                lambda position: self.settings.axes_limits.end.z - position,
            ),
            # r_left and r_right are direct aliases to a and b respectively. This is done to maintain orthogonal names
            # for all axes & actuators used for each nozzle.
            VirtualAxis(
                "r_left",
                "a",
            ),
            VirtualAxis(
                "r_right",
                "b",
            ),
        ]

        self._state_helper = StateHelper(MotionControllerState(), self._virtual_axes)
        self.state = self._state_helper.state
        self.on_state_changed = self._state_helper.on_state_changed

        self._reset_state()

        # TODO: The on_disconnected event can execute from one of the serial IO background threads, which could cause
        # some weird shit if we're not careful. Right now, these callbacks generally just reset state and don't try
        # to do any I/O, so they seem fine for now.
        self._gcodeio.on_connected(self.handle_connected)
        self._gcodeio.on_disconnected(self.handle_disconnected)

        self.set_backlash_compensation()

    def _reset_state(self):
        self._state_helper.set(
            MotionControllerState(
                connected=self._gcodeio.state().connected,
                # Physical axes
                axes=dict(
                    x=AxisState(kind="linear"),
                    y=AxisState(kind="linear"),
                    z=AxisState(kind="linear"),
                    a=AxisState(kind="rotational", homed=True),
                    b=AxisState(kind="rotational", homed=True),
                ),
                # Actuators and effectors
                lights=dict(
                    top=self.settings.default_top_light,
                    bottom=self.settings.default_bottom_light,
                ),
                pumps=dict(
                    left=False,
                    right=False,
                ),
                valves=dict(
                    left=False,
                    right=False,
                ),
                pressures=dict(
                    left=0,
                    right=0,
                ),
            )
        )

    def handle_connected(self, port: str):
        self._log.info("gcodeio connected, initalizing")
        try:
            self.reset()
        except TimeoutError, CancelledError:
            self._log.warn("failed to reset controller, returning to disconnected state")
            self._reset_state()

    def handle_disconnected(self, err):
        self._log.info("gcodeio disconnected, resetting")
        self._reset_state()

    @override
    def gcode(self, command: str) -> str:
        return self._gcodeio.send(command).result()

    @override
    def reset(self):
        self._reset_state()

        try:
            # Try to read the firmware info to validate the connection as sometimes the port will open and look valid
            # but actually trying to communicate will cause a timeout.
            firmware_info = self.read_firmware_info()
            self._log.success("connected, configuring motion controller", firmware_info=firmware_info)
        except (TimeoutError, CancelledError) as err:
            self._log.error("timeout/cancelled while reading firmware info, connection invalid?", err=err)
            raise

        # Set host keepalive
        self.gcode(gcode.encode(m=113, s=2))
        # Absolute positioning
        self.gcode(gcode.encode(g=90))
        # Millimeter units
        self.gcode(gcode.encode(g=21))
        # Disable printer inactivity timeout
        self.gcode(gcode.encode(m=85, s=0))
        # Set a reasonable stepper idle time (1 hour)
        self.gcode(gcode.encode(m=18, s=60 * 60))

        # Reset all lights, pumps, and valves
        self.set_light("top", *self.settings.default_top_light)
        self.set_light("bottom", *self.settings.default_bottom_light)

        for k in self.state().pumps:
            self.disable_pump(k)
        for k in self.state().valves:
            self.disable_valve(k)

        # Enable steppers
        self.enable_movement()

        # Set default acceleration and feedrate
        self.set_movement_speed()

        self._log.success("ready for commands")

    @override
    def set_movement_speed(self, velocity_mm_s: float | None = None, acceleration_mm_s2: float | None = None):
        if velocity_mm_s is None:
            velocity_mm_s = self.settings.velocity_mm_s
        if acceleration_mm_s2 is None:
            acceleration_mm_s2 = self.settings.acceleration_mm_s2

        velocity_mm_m = velocity_mm_s * 60

        self.gcode(gcode.encode(g=0, f=velocity_mm_m))
        self.gcode(gcode.encode(g=1, f=velocity_mm_m))
        self.gcode(gcode.encode(m=204, p=acceleration_mm_s2, t=acceleration_mm_s2, r=acceleration_mm_s2))

    def set_backlash_compensation(self, *, enabled: bool | None = None, direction: Vec2 | None = None):
        if enabled is not None:
            self.settings.backlash_compensation = enabled
        if direction is not None:
            self.settings.backlash_compensation_direction = direction

        if self.settings.backlash_compensation:
            self._backlash_compensation = OneSidedBacklashCompensation(
                direction=self.settings.backlash_compensation_direction
            )
        else:
            self._backlash_compensation = NoBacklashCompensation()

    @override
    def read_firmware_info(self) -> str:
        res = self.gcode(gcode.encode(m=115))
        self._state_helper.update(firmware_info=res)
        return res

    def _read_trinamic_info(self) -> str:
        return self.gcode(gcode.encode(m=122))

    @override
    def read_debug_info(self) -> str:
        trinamic_info = self._read_trinamic_info()
        self._state_helper.update(debug_info=trinamic_info)
        return trinamic_info

    @override
    def emergency_stop(self) -> None:
        # TODO: This should jump the command queue.
        self.gcode(gcode.encode(m=112))

    @override
    def home(self, axes: list[str]) -> None:
        axes_set = set(axes)
        for axis in self._virtual_axes:
            axis.apply_home(axes_set)

        self.gcode(gcode.encode(g=28, **dict.fromkeys(axes_set, True)))

        self._state_helper.update_homed(axes_set)

        # Update reported_position for all axes
        self.read_position()

    @override
    def set_homed(self, axes: list[str]) -> None:
        axes_set = set(axes)
        for axis in self._virtual_axes:
            axis.apply_home(axes_set)

        self._state_helper.update_homed(axes_set, homed=True, clear_positions=False)

    @override
    def clear_homed(self, axes: list[str]) -> None:
        axes_set = set(axes)
        for axis in self._virtual_axes:
            axis.apply_home(axes_set)

        self._state_helper.update_homed(axes_set, homed=False, clear_positions=False)

    def _move(self, axes: dict[str, float]) -> None:
        for axis in self._virtual_axes:
            axis.apply_move(axes)

        # Constrain movement on primary x, y, and z axes
        if self.settings.apply_axis_limits:
            for dim, axis in enumerate(("x", "y", "z")):
                if axis in axes:
                    axes[axis] = self.settings.axes_limits.constrain_scalar(dim, axes[axis])

        self._state_helper.update_positions(axes)

        self.gcode(gcode.encode(g=0, **axes))

    @override
    def move(self, axes: dict[str, float]) -> None:
        if self.settings.backlash_compensation and ("x" in axes or "y" in axes):
            state = self.state()
            start = Vec2(state.position["x"], state.position["y"])
            dest = Vec2(axes.pop("x", start.x), axes.pop("y", start.y))

            for mx, my in self._backlash_compensation.apply(start, dest):
                self._move(axes=dict(x=mx, y=my, **axes))

            return None

        return self._move(axes)

    @override
    def safe_z(self) -> None:
        return self.move(dict(z=self.settings.safe_z))

    @override
    def finish_moves(self) -> None:
        self.gcode(gcode.encode(m=400))

    @override
    def read_position(self) -> dict[str, float]:
        result = self.gcode(gcode.encode(m=114))
        report = gcode.parse_position_report(result)
        return self._state_helper.update_reported_positions(report)

    @override
    def enable_movement(self) -> None:
        self.gcode(gcode.encode(m=17))
        self._state_helper.update(movement_enabled=True)

    @override
    def disable_movement(self) -> None:
        self.gcode(gcode.encode(m=18))
        self._state_helper.update(movement_enabled=False)

    @override
    def set_light(self, which: str, r: int, g: int, b: int, a: int = 255) -> None:
        s = _LIGHT_MAP[which]

        self.gcode(gcode.encode(m=150, p=a, r=r, u=g, b=b, s=s))

        self._state_helper.update_light(which, r, g, b, a)

    @override
    def enable_pump(self, which: str) -> None:
        pump_idx = _PUMP_MAP[which]

        self.gcode(gcode.encode(m=106, p=pump_idx, s=255))

        self._state_helper.update_pump(which, enabled=True)

    @override
    def disable_pump(self, which: str) -> None:
        pump_idx = _PUMP_MAP[which]

        self.gcode(gcode.encode(m=107, p=pump_idx))

        self._state_helper.update_pump(which, enabled=False)

    @override
    def enable_valve(self, which: str) -> None:
        valve_idx = _VALVE_MAP[which]

        self.gcode(gcode.encode(m=106, p=valve_idx, s=255))

        self._state_helper.update_valve(which, enabled=True)

    @override
    def disable_valve(self, which: str) -> None:
        valve_idx = _VALVE_MAP[which]

        self.gcode(gcode.encode(m=107, p=valve_idx))

        self._state_helper.update_valve(which, enabled=False)

    @override
    def enable_vacuum(self, which: str) -> None:
        self.enable_pump(which)
        self.enable_valve(which)

    @override
    def disable_vacuum(self, which: str) -> None:
        self.disable_pump(which)
        self.disable_valve(which)

    @override
    def read_pressure(self, which: str) -> float:
        mux_channel = _PRESSURE_MAP[which]
        self._sensor_mux.select_channel(mux_channel)

        pressure = self._pressure_sensor.read_pressure()

        self._state_helper.update_pressure(which, pressure)

        return pressure
