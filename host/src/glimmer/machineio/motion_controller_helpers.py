# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

from glimmer.common.pydantic_ext import model_replace
from glimmer.common.simple_observable_state import SimpleObservableState

from .motion_controller import AxisState, MotionControllerState


class StateHelper:
    """A helper for MotionController implementations to manage state consistently."""

    def __init__(self, initial_state: MotionControllerState, virtual_axes: list[VirtualAxis]) -> None:
        super().__init__()
        self.virtual_axes = virtual_axes
        self.state, self.__set_state, _, self.on_state_changed = SimpleObservableState.create(
            initial_state.model_copy(deep=True)
        )

    def set(self, state: MotionControllerState):
        for axis in self.virtual_axes:
            axis.apply_state(state)
        self.__set_state(state)

    def update(self, **kwargs):
        state = model_replace(self.state(), **kwargs)
        self.set(state)

    def update_homed(self, axes: Iterable[str], *, homed: bool = True, clear_positions: bool = True):
        state = self.state()
        for name in axes:
            axis = state.axes[name]
            axis.homed = homed
            if clear_positions:
                axis.position = 0
                axis.reported_position = 0
        self.set(state)

    def update_positions(self, axes: dict[str, float]):
        state = self.state()
        for name, position in axes.items():
            state.axes[name].position = position
        self.set(state)

    def update_reported_positions(self, reported: dict[str, float]) -> dict[str, float]:
        state = self.state()

        for name, axis in state.axes.items():
            if axis.virtual:
                continue

            position = reported.get(name)
            if position is None:
                continue

            axis.reported_position = position
            axis.position = position

        self.set(state)

        return {name: axis.reported_position for name, axis in self.state().axes.items()}

    def update_light(self, which: str, r: int, g: int, b: int, a: int) -> None:
        lights = self.state().lights
        lights[which] = (r, g, b, a)
        self.update(lights=lights)

    def update_pump(self, which: str, *, enabled: bool):
        pumps = self.state().pumps
        pumps[which] = enabled
        self.update(pumps=pumps)

    def update_valve(self, which: str, *, enabled: bool):
        valves = self.state().valves
        valves[which] = enabled
        self.update(valves=valves)

    def update_pressure(self, which: str, pressure: float):
        pressures = self.state().pressures
        pressures[which] = pressure
        self.update(pressures=pressures)


class VirtualAxis:
    """A helper for MotionController implementations that use virtual axes."""

    def __init__(
        self,
        name: str,
        reference_axis: str,
        ref_to_virt: VirtualAxisPositionFn = lambda position: position,
        virt_to_ref: VirtualAxisPositionFn = lambda position: position,
    ):
        super().__init__()
        self.name = name
        self.reference_axis = reference_axis
        self.ref_to_virt = ref_to_virt
        self.virt_to_ref = virt_to_ref

    def apply_state(self, state: MotionControllerState):
        ref: AxisState = state.axes[self.reference_axis]
        axis_state = AxisState(
            position=self.ref_to_virt(ref.position),
            reported_position=self.ref_to_virt(ref.reported_position),
            kind=ref.kind,
            homed=ref.homed,
            virtual=True,
        )
        state.axes[self.name] = axis_state

    def apply_move(self, axes_to_move: dict[str, float]):
        position = axes_to_move.pop(self.name, None)
        if position is None:
            return

        axes_to_move[self.reference_axis] = self.virt_to_ref(position)

    def apply_home(self, axes_to_home: set[str]) -> None:
        if self.name in axes_to_home:
            axes_to_home.add(self.reference_axis)
            axes_to_home.remove(self.name)


class VirtualAxisPositionFn(Protocol):
    def __call__(self, position: float) -> float: ...
