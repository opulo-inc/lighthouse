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

from __future__ import annotations

from typing import Literal, Protocol

import pydantic

from glimmer.common.events import Listen

type LightRGBA = tuple[int, int, int, int]


class AxisState(pydantic.BaseModel):
    position: float = 0
    reported_position: float = 0
    kind: Literal["linear", "rotational"] = "linear"
    homed: bool = False
    virtual: bool = False


class MotionControllerState(pydantic.BaseModel):
    connected: bool = False
    axes: dict[str, AxisState] = pydantic.Field(default_factory=dict)
    firmware_info: str = ""
    debug_info: str = ""
    movement_enabled: bool = True
    pumps: dict[str, bool] = pydantic.Field(default_factory=dict)
    valves: dict[str, bool] = pydantic.Field(default_factory=dict)
    lights: dict[str, LightRGBA] = pydantic.Field(default_factory=dict)
    pressures: dict[str, float] = pydantic.Field(default_factory=dict)

    @pydantic.computed_field
    @property
    def position(self) -> dict[str, float]:
        return {axis: state.position for axis, state in self.axes.items()}

    @pydantic.computed_field
    @property
    def homed(self) -> bool:
        return all(state.homed for state in self.axes.values() if state.kind == "linear")

    @pydantic.computed_field
    @property
    def physical_axes(self) -> list[str]:
        return [name for name, axis in self.axes.items() if axis.virtual is False]

    @pydantic.computed_field
    @property
    def virtual_axes(self) -> list[str]:
        return [name for name, axis in self.axes.items() if axis.virtual is True]


class IMotionController(Protocol):
    on_state_changed: Listen[MotionControllerState]

    def state(self) -> MotionControllerState: ...
    def gcode(self, command: str) -> str: ...
    def reset(self) -> None: ...
    def read_firmware_info(self) -> str: ...
    def set_movement_speed(self, velocity_mm_s: float | None = None, acceleration_mm_s2: float | None = None): ...
    def read_debug_info(self) -> str: ...
    def home(self, axes: list[str]) -> None: ...
    def set_homed(self, axes: list[str]) -> None: ...
    def clear_homed(self, axes: list[str]) -> None: ...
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
