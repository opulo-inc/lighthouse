# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""A MotionController is the lowest-level abstraction for communicating with and
controlling the complete machine.

Although at the moment Glimmer only supports the Lumen, other machines and even
future revisions of the Lumen could necessitate differences in how and what to
communicate to the control board. MotionController serves to provide a very thin
layer over the basic hardware bits: axes, lights, pumps, valves, and pressure
sensors - basically, hiding GCode or whatever transport from the higher layers.
"""

from dataclasses import dataclass
from typing import Any, Literal, Protocol, override

import pydantic

from glimmer.common.events import Event
from glimmer.common.simple_observable_state import SimpleObservableState

type LightRGBA = tuple[int, int, int, int]


class AxisState(pydantic.BaseModel):
    position: float = 0
    reported_position: float = 0
    kind: Literal["linear", "rotational"] = "linear"
    homed: bool = False
    virtual: bool = False


class MotionControllerState(pydantic.BaseModel):
    axes: dict[str, AxisState] = pydantic.Field(default_factory=dict)
    firmware_info: str = ""
    debug_info: str = ""
    movement_enabled: bool = True
    pumps: dict[str, bool] = pydantic.Field(default_factory=dict)
    valves: dict[str, bool] = pydantic.Field(default_factory=dict)
    lights: dict[str, LightRGBA] = pydantic.Field(default_factory=dict)
    pressures: dict[str, float] = pydantic.Field(default_factory=dict)


class IMotionController(Protocol):
    on_state_changed: Event[MotionControllerState]

    def state(self) -> MotionControllerState: ...
    def gcode(self, command: str) -> str: ...
    def connect(self): ...
    def reset(self) -> None: ...
    def read_firmware_info(self) -> str: ...
    def set_movement_speed(self, velocity_mm_s: float | None = None, acceleration_mm_s2: float | None = None): ...
    def read_debug_info(self) -> str: ...
    def home(self, axes: list[str]) -> None: ...
    def move(self, axes: dict[str, float]) -> None: ...
    def safe_z(self) -> None: ...
    def finish_moves(self) -> None: ...
    def emergency_stop(self) -> None: ...
    def read_position(self) -> dict[str, float]: ...
    def enable_movement(self) -> None: ...
    def disable_movement(self) -> None: ...
    def set_light(self, which: str, r: int, g: int, b: int, a: int = 255) -> None: ...
    def enable_pump(self, which: str) -> None: ...
    def disable_pump(self, which: str) -> None: ...
    def enable_valve(self, which: str) -> None: ...
    def disable_valve(self, which: str) -> None: ...
    def enable_vacuum(self, which: str) -> None: ...
    def disable_vacuum(self, which: str) -> None: ...
    def read_pressure(self, which: str) -> float: ...


class MotionControllerStub(IMotionController):
    @dataclass
    class Event:
        action: str
        args: dict[str, Any]

        def __iter__(self):
            yield self.action
            yield self.args

        @override
        def __eq__(self, other):
            if isinstance(other, self.__class__):
                return super().__eq__(other)

            if isinstance(other, str):
                return self.action == other

            return tuple(self) == other

    def __init__(self) -> None:
        super().__init__()
        self.events = []
        self.state, self.set_state, self.update_state, self.on_state_changed = SimpleObservableState.create(
            MotionControllerState()
        )

    def __record(self, action, **args):
        self.events.append(self.Event(action, args=args))

    @override
    def gcode(self, command):
        self.__record("gcode", command=command)
        return ""

    @override
    def connect(self):
        self.__record(action="connect")

    @override
    def reset(self):
        self.__record(action="reset")

    @override
    def read_firmware_info(self):
        self.__record(action="read_firmware_info")
        return ""

    @override
    def read_debug_info(self):
        self.__record(action="read_debug_info")
        return ""

    @override
    def emergency_stop(self):
        self.__record(action="emergency_stop")

    @override
    def enable_movement(self):
        self.__record(action="enable_movement")

    @override
    def disable_movement(self):
        self.__record(action="disable_movement")

    @override
    def set_movement_speed(self, velocity_mm_s=None, acceleration_mm_s2=None):
        self.__record("set_movement_speed", velocity_mm_s=velocity_mm_s, acceleration_mm_s2=acceleration_mm_s2)

    @override
    def read_position(self):
        self.__record(action="read_position")
        return {}

    @override
    def home(self, axes):
        self.__record("home", axes=axes)

    @override
    def safe_z(self):
        self.__record("safe_z")

    @override
    def move(self, axes):
        self.__record("move", axes=axes)

    @override
    def finish_moves(self) -> None:
        self.__record("finish_moves")

    @override
    def set_light(self, which, r, g, b, a=255):
        self.__record("enable_pump", r=r, g=g, b=b, a=a)

    @override
    def enable_pump(self, which):
        self.__record("enable_pump", which=which)

    @override
    def disable_pump(self, which):
        self.__record("disable_pump", which=which)

    @override
    def enable_valve(self, which):
        self.__record("enable_valve", which=which)

    @override
    def disable_valve(self, which):
        self.__record("disable_valve", which=which)

    @override
    def enable_vacuum(self, which):
        self.__record("enable_vacuum", which=which)

    @override
    def disable_vacuum(self, which):
        self.__record("disable_vacuum", which=which)

    @override
    def read_pressure(self, which):
        self.__record("read_pressure", which=which)
        return 0
