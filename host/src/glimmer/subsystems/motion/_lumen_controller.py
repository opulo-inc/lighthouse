# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""MotionController implementation for the Lumen control board."""

from typing import override

from glimmer.subsystems.machineio import AbstractGCodeIO, AbstractI2CIO, gcode

from ._drivers.pca9545a import PCA9545A
from ._drivers.xgzp6857d import XGZP6857D
from .controller import AbstractMotionController, AxisState, LightRGBA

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


class LumenController(AbstractMotionController):
    def __init__(self, gcodeio: AbstractGCodeIO, i2cio: AbstractI2CIO):
        super().__init__()
        self._gcodeio = gcodeio
        self._i2cio = i2cio
        self._pressure_sensor = XGZP6857D(self._i2cio)
        self._sensor_mux = PCA9545A(self._i2cio)

        self._physical_axes = {"x", "y", "z", "a", "b"}
        self._virtual_axes = {"z_left", "z_right", "r_left", "r_right"}
        self._z_axis_limit = _DEFAULT_Z_AXIS_LIMIT
        self._z_axis_safe = _DEFAULT_Z_SAFE

        self.__reset_state()

    def __reset_state(self):
        # Physical axes
        self.state.axes["x"] = AxisState(kind="linear")
        self.state.axes["y"] = AxisState(kind="linear")
        self.state.axes["z"] = AxisState(kind="linear")
        self.state.axes["a"] = AxisState(kind="rotational", homed=True)
        self.state.axes["b"] = AxisState(kind="rotational", homed=True)

        # Virtual axes
        self.state.axes["z_left"] = AxisState(kind="linear", virtual=True)
        self.state.axes["z_right"] = AxisState(kind="linear", virtual=True)
        self.state.axes["r_left"] = AxisState(kind="rotational", homed=True, virtual=True)
        self.state.axes["r_right"] = AxisState(kind="rotational", homed=True, virtual=True)

        # Actuators/effectors
        self.state.lights["top"] = _DEFAULT_TOP_LIGHT
        self.state.lights["bottom"] = _DEFAULT_BOTTOM_LIGHT
        self.state.pumps["left"] = False
        self.state.pumps["right"] = False
        self.state.valves["left"] = False
        self.state.valves["right"] = False
        self.state.pressures["left"] = 0
        self.state.pressures["right"] = 0

    def _update_virtual_axes_state(self):
        # For the Lumen, z_left and z_right are mapped to the single physical z axis. z_left is simply the same as z,
        # while z_right is "inverted" - when the left nozzle goes down, the right goes up and vice-versa.
        self.state.axes["z_left"].position = self.state.axes["z"].position
        self.state.axes["z_left"].reported_position = self.state.axes["z"].reported_position
        self.state.axes["z_left"].homed = self.state.axes["z"].homed

        self.state.axes["z_right"].position = self._z_axis_limit - self.state.axes["z"].position
        self.state.axes["z_right"].reported_position = self._z_axis_limit - self.state.axes["z"].reported_position
        self.state.axes["z_right"].homed = self.state.axes["z"].homed

        # r_left and r_right are direct aliases to a and b respectively. This is done to maintain orthogonal for all
        # axes & actuators used for each nozzle.
        self.state.axes["r_left"].position = self.state.axes["a"].position
        self.state.axes["r_left"].reported_position = self.state.axes["a"].reported_position

        self.state.axes["r_right"].position = self.state.axes["b"].position
        self.state.axes["r_right"].reported_position = self.state.axes["b"].reported_position

    @override
    def gcode(self, command: str) -> str:
        return self._gcodeio.send(command).result()

    @override
    def reset(self):
        self.__reset_state()

        # Set host keepalive
        _ = self.gcode(gcode.encode(m=113, s=2))
        # Absolute positioning
        _ = self.gcode(gcode.encode(g=90))
        # Millimeter units
        _ = self.gcode(gcode.encode(g=21))
        # Disable inactivity timeout
        _ = self.gcode(gcode.encode(m=85, s=0))

        # Reset all lights, pumps, and valves
        self.set_light("top", _DEFAULT_TOP_LIGHT)
        self.set_light("bottom", _DEFAULT_BOTTOM_LIGHT)

        for k in self.state.pumps:
            self.disable_pump(k)
        for k in self.state.valves:
            self.disable_valve(k)

        # Enable steppers
        self.enable_movement()

        # Set default acceleration and feedrate
        self.set_movement_speed()

        self.notify_state_changed()

    @override
    def set_movement_speed(self, velocity_mm_s: float | None = None, acceleration_mm_s2: float | None = None):
        if velocity_mm_s is None:
            velocity_mm_s = _DEFAULT_VELOCITY_MM_S
        if acceleration_mm_s2 is None:
            acceleration_mm_s2 = _DEFAULT_ACCELERATION_MM_S2

        velocity_mm_m = velocity_mm_s * 60

        _ = self.gcode(gcode.encode(g=0, f=velocity_mm_m))
        _ = self.gcode(gcode.encode(g=1, f=velocity_mm_m))
        _ = self.gcode(gcode.encode(m=204, p=acceleration_mm_s2, t=acceleration_mm_s2, r=acceleration_mm_s2))

    @override
    def read_firmware_info(self) -> str:
        res = self.gcode(gcode.encode(m=115))
        self.state.firmware_info = res
        self.notify_state_changed()
        return res

    def _read_trinamic_info(self) -> str:
        return self.gcode(gcode.encode(m=122))

    @override
    def read_debug_info(self) -> str:
        trinamic_info = self._read_trinamic_info()
        self.state.debug_info = trinamic_info
        self.notify_state_changed()
        return trinamic_info

    @override
    def emergency_stop(self) -> None:
        # TODO: This should jump the command queue.
        _ = self.gcode(gcode.encode(m=112))

    @override
    def home(self, *axes: str) -> None:
        axes_set = set(axes)

        # Handle virtual axes
        if "z_left" in axes_set or "z_right" in axes_set:
            axes_set.add("z")

        return self._home(*axes_set)

    def _home(self, *axes: str) -> None:
        # Remove any virtual axes from the set.
        axes = tuple(x for x in axes if x in self._physical_axes)

        _ = self.gcode(gcode.encode(g=28, **{axis: True for axis in axes}))

        for k in axes:
            axis = self.state.axes[k]
            axis.homed = True
            axis.position = 0
            axis.reported_position = 0

        self._update_virtual_axes_state()

        # Update reported_position for all axes
        _ = self.read_position()

    @override
    def move(self, **axes: float) -> None:
        # Handle virtual axes
        if "z_left" in axes:
            axes["z"] = axes.pop("z_left")
        if "z_right" in axes:
            axes["z"] = self._z_axis_limit - axes.pop("z_right")
        if "r_left" in axes:
            axes["a"] = axes.pop("r_left")
        if "r_right" in axes:
            axes["b"] = axes.pop("r_right")

        for k, v in axes.items():
            axis = self.state.axes[k]
            axis.position = v

        self._update_virtual_axes_state()
        self.notify_state_changed()
        _ = self.gcode(gcode.encode(g=0, **axes))

    @override
    def safe_z(self) -> None:
        return self.move(z=self._z_axis_safe)

    @override
    def finish_moves(self) -> None:
        _ = self.gcode(gcode.encode(m=400))

    @override
    def read_position(self) -> dict[str, float]:
        result = self.gcode(gcode.encode(m=114))
        report = gcode.parse_position_report(result)

        for axis_name in self._physical_axes:
            axis = self.state.axes[axis_name]
            pos = report.get(axis_name, None)
            if pos is not None:
                axis.position = axis.reported_position = pos

        # Handle virtual axes
        self._update_virtual_axes_state()
        self.notify_state_changed()

        return {name: axis.reported_position for name, axis in self.state.axes.items()}

    @override
    def enable_movement(self) -> None:
        _ = self.gcode(gcode.encode(m=17))
        self.state.movement_enabled = True
        self.notify_state_changed()

    @override
    def disable_movement(self) -> None:
        _ = self.gcode(gcode.encode(m=18))
        self.state.movement_enabled = False
        self.notify_state_changed()

    @override
    def set_light(self, which: str, color: LightRGBA = (255, 255, 255, 255)) -> None:
        r, g, b, a = color
        s = _LIGHT_MAP[which]

        _ = self.gcode(gcode.encode(m=150, p=a, r=r, u=g, b=b, s=s))

        self.state.lights[which] = color
        self.notify_state_changed()

    @override
    def enable_pump(self, which: str) -> None:
        pump_idx = _PUMP_MAP[which]

        _ = self.gcode(gcode.encode(m=106, p=pump_idx, s=255))

        self.state.pumps[which] = True
        self.notify_state_changed()

    @override
    def disable_pump(self, which: str) -> None:
        pump_idx = _PUMP_MAP[which]

        _ = self.gcode(gcode.encode(m=107, p=pump_idx))

        self.state.pumps[which] = False
        self.notify_state_changed()

    @override
    def enable_valve(self, which: str) -> None:
        valve_idx = _VALVE_MAP[which]

        _ = self.gcode(gcode.encode(m=106, p=valve_idx, s=255))

        self.state.valves[which] = True
        self.notify_state_changed()

    @override
    def disable_valve(self, which: str) -> None:
        valve_idx = _VALVE_MAP[which]

        _ = self.gcode(gcode.encode(m=107, p=valve_idx))

        self.state.valves[which] = False
        self.notify_state_changed()

    @override
    def read_pressure(self, which: str) -> float:
        mux_channel = _PRESSURE_MAP[which]
        self._sensor_mux.select_channel(mux_channel)

        pressure = self._pressure_sensor.read_pressure()

        self.state.pressures[which] = pressure
        self.notify_state_changed()
        return pressure
