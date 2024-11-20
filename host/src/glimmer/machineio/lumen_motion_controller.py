# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""MotionController implementation for the Lumen control board."""

from typing import override

from glimmer.common import logging
from glimmer.common.simple_observable_state import SimpleObservableState

from . import gcode
from .gcodeio import IGCodeIO
from .i2cio import II2CIO
from .motion_controller import AxisState, IMotionController, MotionControllerState
from .pca9545a import PCA9545A
from .xgzp6857d import XGZP6857D

_DEFAULT_TOP_LIGHT = (255, 255, 255, 255)
_DEFAULT_BOTTOM_LIGHT = (255, 255, 255, 255)
_DEFAULT_VELOCITY_MM_S = 130
_DEFAULT_ACCELERATION_MM_S2 = 3000
_DEFAULT_Z_AXIS_LIMIT = 63
_DEFAULT_Z_SAFE = 63 / 2

_PUMP_MAP = dict(left=0, right=2)
_VALVE_MAP = dict(left=1, right=3)
_PRESSURE_MAP = dict(left=0, right=1)
_LIGHT_MAP = dict(bottom=0, top=1)


class LumenMotionController(IMotionController):
    def __init__(self, gcodeio: IGCodeIO, i2cio: II2CIO):
        super().__init__()
        self._log = logging.bind(prefix="motion")
        self._gcodeio = gcodeio
        self._i2cio = i2cio
        self._pressure_sensor = XGZP6857D(self._i2cio)
        self._sensor_mux = PCA9545A(self._i2cio)

        self._physical_axes = {"x", "y", "z", "a", "b"}
        self._virtual_axes = {"z_left", "z_right", "r_left", "r_right"}
        self._z_axis_limit = _DEFAULT_Z_AXIS_LIMIT
        self._z_axis_safe = _DEFAULT_Z_SAFE

        self.state, self._set_state, self._update_state, self.on_state_changed = SimpleObservableState.create(
            MotionControllerState()
        )
        self._reset_state()

    def _reset_state(self):
        state = MotionControllerState()

        # Physical axes
        state.axes["x"] = AxisState(kind="linear")
        state.axes["y"] = AxisState(kind="linear")
        state.axes["z"] = AxisState(kind="linear")
        state.axes["a"] = AxisState(kind="rotational", homed=True)
        state.axes["b"] = AxisState(kind="rotational", homed=True)

        # Virtual axes
        state.axes["z_left"] = AxisState(kind="linear", virtual=True)
        state.axes["z_right"] = AxisState(kind="linear", virtual=True)
        state.axes["r_left"] = AxisState(kind="rotational", homed=True, virtual=True)
        state.axes["r_right"] = AxisState(kind="rotational", homed=True, virtual=True)

        # Actuators/effectors
        state.lights["top"] = _DEFAULT_TOP_LIGHT
        state.lights["bottom"] = _DEFAULT_BOTTOM_LIGHT
        state.pumps["left"] = False
        state.pumps["right"] = False
        state.valves["left"] = False
        state.valves["right"] = False
        state.pressures["left"] = 0
        state.pressures["right"] = 0

        self._set_state(state)

    def _update_virtual_axes_state(self):
        state = self.state()
        axes = state.axes

        # For the Lumen, z_left and z_right are mapped to the single physical z axis. z_left is simply the same as z,
        # while z_right is "inverted" - when the left nozzle goes down, the right goes up and vice-versa.
        axes["z_left"].position = axes["z"].position
        axes["z_left"].reported_position = axes["z"].reported_position
        axes["z_left"].homed = axes["z"].homed

        axes["z_right"].position = self._z_axis_limit - axes["z"].position
        axes["z_right"].reported_position = self._z_axis_limit - axes["z"].reported_position
        axes["z_right"].homed = axes["z"].homed

        # r_left and r_right are direct aliases to a and b respectively. This is done to maintain orthogonal for all
        # axes & actuators used for each nozzle.
        axes["r_left"].position = axes["a"].position
        axes["r_left"].reported_position = axes["a"].reported_position

        axes["r_right"].position = axes["b"].position
        axes["r_right"].reported_position = axes["b"].reported_position

        self._update_state(axes=axes)

    @override
    def gcode(self, command: str) -> str:
        return self._gcodeio.send(command).result()

    @override
    def connect(self):
        self._reset_state()

        try:
            # Try to read the firmware info to validate the connection as sometimes the port will open and look valid
            # but actually trying to communicate will cause a timeout.
            firmware_info = self.read_firmware_info()
            self._log.success("connected", firmware_info=logging.shorten(firmware_info))
        except TimeoutError as err:
            self._log.error("timeout while reading firmware info, connection invalid?", err=err)
            raise

        self.reset()
        self._log.success("controller reset, ready for commands")

    @override
    def reset(self):
        self._reset_state()

        # Read firmware info
        self.read_firmware_info()

        # Set host keepalive
        self.gcode(gcode.encode(m=113, s=2))
        # Absolute positioning
        self.gcode(gcode.encode(g=90))
        # Millimeter units
        self.gcode(gcode.encode(g=21))
        # Set a long inactivity timeout (2 hours)
        self.gcode(gcode.encode(m=85, s=2 * 60 * 60))

        # Reset all lights, pumps, and valves
        self.set_light("top", *_DEFAULT_TOP_LIGHT)
        self.set_light("bottom", *_DEFAULT_BOTTOM_LIGHT)

        for k in self.state().pumps:
            self.disable_pump(k)
        for k in self.state().valves:
            self.disable_valve(k)

        # Enable steppers
        self.enable_movement()

        # Set default acceleration and feedrate
        self.set_movement_speed()

    @override
    def set_movement_speed(self, velocity_mm_s: float | None = None, acceleration_mm_s2: float | None = None):
        if velocity_mm_s is None:
            velocity_mm_s = _DEFAULT_VELOCITY_MM_S
        if acceleration_mm_s2 is None:
            acceleration_mm_s2 = _DEFAULT_ACCELERATION_MM_S2

        velocity_mm_m = velocity_mm_s * 60

        self.gcode(gcode.encode(g=0, f=velocity_mm_m))
        self.gcode(gcode.encode(g=1, f=velocity_mm_m))
        self.gcode(gcode.encode(m=204, p=acceleration_mm_s2, t=acceleration_mm_s2, r=acceleration_mm_s2))

    @override
    def read_firmware_info(self) -> str:
        res = self.gcode(gcode.encode(m=115))
        self._update_state(firmware_info=res)
        return res

    def _read_trinamic_info(self) -> str:
        return self.gcode(gcode.encode(m=122))

    @override
    def read_debug_info(self) -> str:
        trinamic_info = self._read_trinamic_info()
        self._update_state(debug_info=trinamic_info)
        return trinamic_info

    @override
    def emergency_stop(self) -> None:
        # TODO: This should jump the command queue.
        self.gcode(gcode.encode(m=112))

    @override
    def home(self, axes: list[str]) -> None:
        axes_set = set(axes)

        # Handle virtual axes
        if "z_left" in axes_set or "z_right" in axes_set:
            axes_set.add("z")

        return self._home(*axes_set)

    def _home(self, *axes: str) -> None:
        # Remove any virtual axes from the set.
        axes = tuple(x for x in axes if x in self._physical_axes)

        self.gcode(gcode.encode(g=28, **{axis: True for axis in axes}))

        state = self.state()
        for k in axes:
            axis = state.axes[k]
            axis.homed = True
            axis.position = 0
            axis.reported_position = 0

        self._update_virtual_axes_state()

        # Update reported_position for all axes
        self.read_position()

    @override
    def move(self, axes: dict[str, float]) -> None:
        # Handle virtual axes
        if "z_left" in axes:
            axes["z"] = axes.pop("z_left")
        if "z_right" in axes:
            axes["z"] = self._z_axis_limit - axes.pop("z_right")
        if "r_left" in axes:
            axes["a"] = axes.pop("r_left")
        if "r_right" in axes:
            axes["b"] = axes.pop("r_right")

        state = self.state()
        for k, v in axes.items():
            axis = state.axes[k]
            axis.position = v

        self._update_virtual_axes_state()
        self.gcode(gcode.encode(g=0, **axes))

    @override
    def safe_z(self) -> None:
        return self.move(dict(z=self._z_axis_safe))

    @override
    def finish_moves(self) -> None:
        self.gcode(gcode.encode(m=400))

    @override
    def read_position(self) -> dict[str, float]:
        result = self.gcode(gcode.encode(m=114))
        report = gcode.parse_position_report(result)

        state = self.state()
        for axis_name in self._physical_axes:
            axis = state.axes[axis_name]
            pos = report.get(axis_name, None)
            if pos is not None:
                axis.position = axis.reported_position = pos

        # Handle virtual axes, also calls _update_state()
        self._update_virtual_axes_state()

        return {name: axis.reported_position for name, axis in self.state().axes.items()}

    @override
    def enable_movement(self) -> None:
        self.gcode(gcode.encode(m=17))
        self._update_state(movement_enabled=True)

    @override
    def disable_movement(self) -> None:
        self.gcode(gcode.encode(m=18))
        self._update_state(movement_enabled=False)

    @override
    def set_light(self, which: str, r: int, g: int, b: int, a: int = 255) -> None:
        s = _LIGHT_MAP[which]

        self.gcode(gcode.encode(m=150, p=a, r=r, u=g, b=b, s=s))

        lights = self.state().lights
        lights[which] = (r, g, b, a)
        self._update_state(lights=lights)

    @override
    def enable_pump(self, which: str) -> None:
        pump_idx = _PUMP_MAP[which]

        self.gcode(gcode.encode(m=106, p=pump_idx, s=255))

        pumps = self.state().pumps
        pumps[which] = True
        self._update_state(pumps=pumps)

    @override
    def disable_pump(self, which: str) -> None:
        pump_idx = _PUMP_MAP[which]

        self.gcode(gcode.encode(m=107, p=pump_idx))

        pumps = self.state().pumps
        pumps[which] = False
        self._update_state(pumps=pumps)

    @override
    def enable_valve(self, which: str) -> None:
        valve_idx = _VALVE_MAP[which]

        self.gcode(gcode.encode(m=106, p=valve_idx, s=255))

        valves = self.state().valves
        valves[which] = True
        self._update_state(valves=valves)

    @override
    def disable_valve(self, which: str) -> None:
        valve_idx = _VALVE_MAP[which]

        self.gcode(gcode.encode(m=107, p=valve_idx))

        valves = self.state().valves
        valves[which] = False
        self._update_state(valves=valves)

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

        pressures = self.state().pressures
        pressures[which] = pressure
        self._update_state(pressures=pressures)

        return pressure
