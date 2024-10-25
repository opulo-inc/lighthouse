# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""A MotionController is the lowest-level abstraction for communicating with and
controlling a machine.

Although at the moment Glimmer only supports the Lumen, other machines and even
future revisions of the Lumen could necessitate differences in how and what to
communicate to the control board. MotionController serves to provide a very thin
layer over the basic hardware bits: axes, lights, pumps, valves, and pressure
sensors - basically, hiding GCode or whatever transport from the higher layers.
"""

import abc
from decimal import Decimal
from typing import Literal

import pydantic

from glimmer.common.events import Emitter, Event

type LightRGBA = tuple[int, int, int, int]


class AxisState(pydantic.BaseModel):
    position: Decimal = pydantic.Field(default_factory=Decimal)
    reported_position: Decimal = pydantic.Field(default_factory=Decimal)
    kind: Literal["linear", "rotational"] = "linear"
    homed: bool = False


class MotionControllerState(pydantic.BaseModel):
    axes: dict[str, AxisState] = pydantic.Field(default_factory=dict)
    firmware_info: str = ""
    debug_info: str = ""
    movement_enabled: bool = True
    pumps: dict[str, bool] = pydantic.Field(default_factory=dict)
    valves: dict[str, bool] = pydantic.Field(default_factory=dict)
    lights: dict[str, LightRGBA] = pydantic.Field(default_factory=dict)
    pressures: dict[str, float] = pydantic.Field(default_factory=dict)


class AbstractMotionController(abc.ABC):
    state: MotionControllerState
    on_state_changed: Event[MotionControllerState]

    def __init__(self):
        super().__init__()
        self.state = MotionControllerState()
        self._on_state_changed = Emitter[MotionControllerState]()
        self.on_state_changed = self._on_state_changed.event

    def notify_state_changed(self):
        self._on_state_changed.fire(self.state)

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
    def set_movement_speed(
        self, velocity_mm_s: float | Decimal | None = None, acceleration_mm_s2: float | Decimal | None = None
    ):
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
    def safe_z(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def finish_moves(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def emergency_stop(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def read_position(self) -> dict[str, Decimal]:
        raise NotImplementedError

    @abc.abstractmethod
    def enable_movement(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def disable_movement(self) -> None:
        raise NotImplementedError

    @abc.abstractmethod
    def set_light(self, which: str, color: LightRGBA = (255, 255, 255, 255)) -> None:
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
