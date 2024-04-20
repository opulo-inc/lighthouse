# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""A Controller is the lowest-level abstraction for communicating with a machine.

Although at the moment Glimmer only supports the Lumen, other machines and even
future revisions of the Lumen could necessitate differences in how and what to
communicate to the control board. Controller serves to provide a very thin layer
over the basic hardware bits: axes, lights, pumps, valves, and pressure sensors
- basically, hiding GCode or whatever transport from the higher layers.

Higher-level abstractions like Machine compose these basic bits into concepts
like "Heads". For example, Lumen has a single Z-axis that is shared between the
two heads- Controller doesn't really concern itself with that, but Machine will.
"""

import abc
from decimal import Decimal
from types import SimpleNamespace
from typing import Literal, override

import pydantic
from blinker import Signal

from glimmer.machine.i2c import I2C
from glimmer.machine.pca9545a import PCA9545A
from glimmer.machine.xgzp6857d import XGZP6857D

from . import gcode
from .gcodeio import AbstractGCodeIO

type RGBColorValue = tuple[int, int, int]


class AxisState(pydantic.BaseModel):
    position: Decimal = pydantic.Field(default_factory=Decimal)
    reported_position: Decimal = pydantic.Field(default_factory=Decimal)
    kind: Literal["linear"] | Literal["rotational"] = "linear"
    homed: bool = False


class ControllerState(pydantic.BaseModel):
    axes: dict[str, AxisState] = pydantic.Field(default_factory=dict)
    firmware_info: str = ""
    debug_info: str = ""
    movement_enabled: bool = True
    pumps: dict[str, bool] = pydantic.Field(default_factory=dict)
    valves: dict[str, bool] = pydantic.Field(default_factory=dict)
    lights: dict[str, Literal[False] | RGBColorValue] = pydantic.Field(default_factory=dict)
    pressures: dict[str, float] = pydantic.Field(default_factory=dict)


class AbstractController(abc.ABC):
    state: ControllerState
    state_changed: Signal

    def __init__(self):
        super().__init__()
        self.state = ControllerState()
        self.state_changed = Signal()

    def notify_state_change(self):
        _ = self.state_changed.send(self, state=self.state)

    @abc.abstractmethod
    def gcode(self, command: str) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def reset(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def read_firmware_info(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def read_debug_info(self) -> str:
        raise NotImplementedError

    @abc.abstractmethod
    def home(self, *axes: str) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def move(self, **axes: Decimal) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def finish_moves(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def emergency_stop(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def read_position(self) -> SimpleNamespace:
        raise NotImplementedError

    @abc.abstractmethod
    def enable_movement(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def disable_movement(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def enable_light(self, which: str, *, color: RGBColorValue = (255, 255, 255)) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def disable_light(self, which: str) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def enable_pump(self, which: str) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def disable_pump(self, which: str) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def enable_valve(self, which: str) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def disable_valve(self, which: str) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def read_pressure(self, which: str) -> float:
        raise NotImplementedError


class LumenController(AbstractController):
    def __init__(self, io: AbstractGCodeIO):
        super().__init__()
        self._io = io
        self._i2c = I2C(io)
        self._pressure_sensor = XGZP6857D(self._i2c)
        self._sensor_mux = PCA9545A(self._i2c)
        self.__reset_state()

    def __reset_state(self):
        self.state.axes["x"] = AxisState(kind="linear")
        self.state.axes["y"] = AxisState(kind="linear")
        self.state.axes["z"] = AxisState(kind="linear")
        self.state.axes["a"] = AxisState(kind="linear", homed=True)
        self.state.axes["b"] = AxisState(kind="linear", homed=True)
        self.state.lights["top"] = False
        self.state.lights["bottom"] = False
        self.state.pumps["left"] = False
        self.state.pumps["right"] = False
        self.state.valves["left"] = False
        self.state.valves["right"] = False
        self.state.pressures["left"] = 0
        self.state.pressures["right"] = 0

    @override
    def gcode(self, command: str) -> str:
        return self._io.send(command).result()

    @override
    def reset(self):
        with self.state_changed.muted():
            self.__reset_state()

            # Set host keepalive
            _ = self.gcode(gcode.encode(m=113, s=2))
            # Absolute positioning
            _ = self.gcode(gcode.encode(g=90))
            # Millimeter units
            _ = self.gcode(gcode.encode(g=21))
            # Disable inactivity timeout
            _ = self.gcode(gcode.encode(m=85, s=0))

            # Disable all lights, pumps, and valves
            for k in self.state.lights:
                self.disable_light(k)
            for k in self.state.pumps:
                self.disable_pump(k)
            for k in self.state.valves:
                self.disable_valve(k)

            # Enable steppers
            self.enable_movement()

        self.notify_state_change()

    @override
    def read_firmware_info(self) -> str:
        res = self.gcode(gcode.encode(m=115))
        self.state.firmware_info = res
        self.notify_state_change()
        return res

    def _read_trinamic_info(self) -> str:
        return self.gcode(gcode.encode(m=122))

    @override
    def read_debug_info(self) -> str:
        trinamic_info = self._read_trinamic_info()
        self.state.debug_info = trinamic_info
        self.notify_state_change()
        return trinamic_info

    @override
    def emergency_stop(self) -> None:
        # TODO: This should jump the command queue.
        _ = self.gcode(gcode.encode(m=112))

    @override
    def home(self, *axes: str) -> None:
        _ = self.gcode(gcode.encode(g=28, **{axis: True for axis in axes}))
        for k in axes:
            axis = self.state.axes[k]
            axis.homed = True
            axis.position = Decimal(0)
            axis.reported_position = Decimal(0)

        # Update reported_position for all axes
        _ = self.read_position()

    @override
    def move(self, **axes: Decimal) -> None:
        for k, v in axes.items():
            axis = self.state.axes[k]
            axis.position = v
        self.notify_state_change()

        _ = self.gcode(gcode.encode(g=0, **axes))

    @override
    def finish_moves(self) -> None:
        _ = self.gcode(gcode.encode(m=400))

    @override
    def read_position(self) -> SimpleNamespace:
        result = self.gcode(gcode.encode(m=114))
        report = gcode.parse_position_report(result)

        for name, axis in self.state.axes.items():
            if hasattr(report, name):
                axis.position = getattr(report, name)
                axis.reported_position = getattr(report, name)

        self.notify_state_change()

        return report

    @override
    def enable_movement(self) -> None:
        _ = self.gcode(gcode.encode(m=17))
        self.state.movement_enabled = True
        self.notify_state_change()

    @override
    def disable_movement(self) -> None:
        _ = self.gcode(gcode.encode(m=18))
        self.state.movement_enabled = False
        self.notify_state_change()

    @override
    def enable_light(self, which: str, *, color: RGBColorValue = (255, 255, 255), brightness=255) -> None:
        r, g, b = color
        i = 0 if which == "bottom" else 1
        _ = self.gcode(gcode.encode(m=150, i=i, p=brightness, r=r, u=g, b=b))
        self.state.lights[which] = color
        self.notify_state_change()

    @override
    def disable_light(self, which: str) -> None:
        self.enable_light(which, color=(0, 0, 0), brightness=0)
        self.state.lights[which] = False
        self.notify_state_change()

    @override
    def enable_pump(self, which: str) -> None:
        pump_idx = 0 if which == "left" else 2
        _ = self.gcode(gcode.encode(m=106, p=pump_idx, s=255))
        self.state.pumps[which] = True
        self.notify_state_change()

    @override
    def disable_pump(self, which: str) -> None:
        pump_idx = 0 if which == "left" else 2
        _ = self.gcode(gcode.encode(m=107, p=pump_idx))
        self.state.pumps[which] = False
        self.notify_state_change()

    @override
    def enable_valve(self, which: str) -> None:
        solenoid_idx = 1 if which == "left" else 3
        _ = self.gcode(gcode.encode(m=106, p=solenoid_idx, s=255))
        self.state.valves[which] = True
        self.notify_state_change()

    @override
    def disable_valve(self, which: str) -> None:
        solenoid_idx = 1 if which == "left" else 3
        _ = self.gcode(gcode.encode(m=107, p=solenoid_idx))
        self.state.valves[which] = False
        self.notify_state_change()

    @override
    def read_pressure(self, which: str) -> float:
        mux_channel = 0 if which == "left" else 1
        self._sensor_mux.select_channel(mux_channel)

        pressure = self._pressure_sensor.read_pressure()

        self.state.pressures[which] = pressure
        self.notify_state_change()
        return pressure
