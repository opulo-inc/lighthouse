# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""MotionController implementation for the Lumen control board."""

from decimal import Decimal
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


class LumenController(AbstractMotionController):
    def __init__(self, gcodeio: AbstractGCodeIO, i2cio: AbstractI2CIO):
        super().__init__()
        self._gcodeio = gcodeio
        self._i2cio = i2cio
        self._pressure_sensor = XGZP6857D(self._i2cio)
        self._sensor_mux = PCA9545A(self._i2cio)

        self._physical_axes = ["x", "y", "z", "a", "b"]
        self._z_axis_limit = Decimal(_DEFAULT_Z_AXIS_LIMIT)
        self._z_axis_safe = Decimal(_DEFAULT_Z_SAFE)

        self.__reset_state()

    def __reset_state(self):
        self.state.axes["x"] = AxisState(kind="linear")
        self.state.axes["y"] = AxisState(kind="linear")
        self.state.axes["z"] = AxisState(kind="linear")
        self.state.axes["z1"] = AxisState(kind="linear")
        self.state.axes["z2"] = AxisState(kind="linear")
        self.state.axes["a"] = AxisState(kind="rotational", homed=True)
        self.state.axes["b"] = AxisState(kind="rotational", homed=True)
        self.state.lights["top"] = _DEFAULT_TOP_LIGHT
        self.state.lights["bottom"] = _DEFAULT_BOTTOM_LIGHT
        self.state.pumps["left"] = False
        self.state.pumps["right"] = False
        self.state.valves["left"] = False
        self.state.valves["right"] = False
        self.state.pressures["left"] = 0
        self.state.pressures["right"] = 0

    def _update_virtual_axes_state(self):
        # z1 is a simple alias to z
        self.state.axes["z1"].position = self.state.axes["z"].position
        self.state.axes["z1"].reported_position = self.state.axes["z"].reported_position
        self.state.axes["z1"].homed = self.state.axes["z"].homed

        # z2 is z inverted
        self.state.axes["z2"].position = self._z_axis_limit - self.state.axes["z"].position
        self.state.axes["z2"].reported_position = self._z_axis_limit - self.state.axes["z"].reported_position
        self.state.axes["z2"].homed = self.state.axes["z"].homed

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
    def set_movement_speed(
        self, velocity_mm_s: float | Decimal | None = None, acceleration_mm_s2: float | Decimal | None = None
    ):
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

        # Deal with virtual z1 and z2 axes.
        if "z1" in axes_set or "z2" in axes_set:
            axes_set.discard("z1")
            axes_set.discard("z2")
            axes_set.add("z")

        return self._home(*axes_set)

    def _home(self, *phys_axes: str) -> None:
        _ = self.gcode(gcode.encode(g=28, **{axis: True for axis in phys_axes}))

        for k in phys_axes:
            axis = self.state.axes[k]
            axis.homed = True
            axis.position = Decimal(0)
            axis.reported_position = Decimal(0)

        self._update_virtual_axes_state()

        # Update reported_position for all axes
        _ = self.read_position()

    @override
    def move(self, **axes: Decimal) -> None:
        # Handle virtual z1, z2 axes
        if "z1" in axes:
            dest = axes.pop("z1")
            axes["z"] = dest
        if "z2" in axes:
            dest = axes.pop("z2")
            axes["z"] = self._z_axis_limit - dest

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
    def read_position(self) -> dict[str, Decimal]:
        result = self.gcode(gcode.encode(m=114))
        report = gcode.parse_position_report(result)

        for axis_name in self._physical_axes:
            axis = self.state.axes[axis_name]
            if hasattr(report, axis_name):
                axis.position = getattr(report, axis_name)
                axis.reported_position = getattr(report, axis_name)

        # Handle virtual z1, z2 axes
        self._update_virtual_axes_state()
        self.notify_state_changed()

        return {k: Decimal(v) for k, v in report.__dict__.items()}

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
        s = 0 if which == "bottom" else 1

        _ = self.gcode(gcode.encode(m=150, p=a, r=r, u=g, b=b, s=s))

        self.state.lights[which] = color
        self.notify_state_changed()

    @override
    def enable_pump(self, which: str) -> None:
        pump_idx = 0 if which == "left" else 2
        _ = self.gcode(gcode.encode(m=106, p=pump_idx, s=255))
        self.state.pumps[which] = True
        self.notify_state_changed()

    @override
    def disable_pump(self, which: str) -> None:
        pump_idx = 0 if which == "left" else 2
        _ = self.gcode(gcode.encode(m=107, p=pump_idx))
        self.state.pumps[which] = False
        self.notify_state_changed()

    @override
    def enable_valve(self, which: str) -> None:
        solenoid_idx = 1 if which == "left" else 3
        _ = self.gcode(gcode.encode(m=106, p=solenoid_idx, s=255))
        self.state.valves[which] = True
        self.notify_state_changed()

    @override
    def disable_valve(self, which: str) -> None:
        solenoid_idx = 1 if which == "left" else 3
        _ = self.gcode(gcode.encode(m=107, p=solenoid_idx))
        self.state.valves[which] = False
        self.notify_state_changed()

    @override
    def read_pressure(self, which: str) -> float:
        mux_channel = 0 if which == "left" else 1
        self._sensor_mux.select_channel(mux_channel)

        pressure = self._pressure_sensor.read_pressure()

        self.state.pressures[which] = pressure
        self.notify_state_changed()
        return pressure
