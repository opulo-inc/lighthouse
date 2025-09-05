# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, override

from .motion_controller import AxisState, IMotionController, MotionControllerState
from .motion_controller_helpers import StateHelper, VirtualAxis


class MotionControllerStub(IMotionController):
    """Stub implementation of MotionController for testing."""

    # TODO: This pattern should probably have a more robust implementation that lives in glimmer.common.testing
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

        @override
        def __hash__(self):
            return object.__hash__(self)

    def __init__(self, initial_state: MotionControllerState, virtual_axes: list[VirtualAxis]) -> None:
        super().__init__()
        self.events = []
        self.virtual_axes = virtual_axes
        self.initial_state = initial_state
        self.state_helper = StateHelper(initial_state, self.virtual_axes)
        self.state = self.state_helper.state
        self.on_state_changed = self.state_helper.on_state_changed
        self.__reset()

    @classmethod
    def create(cls):
        """Creates a MotionControllerStub that mostly looks like a LumenMotionController."""
        initial_state = MotionControllerState(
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
                top=(0, 0, 0, 0),
                bottom=(0, 0, 0, 0),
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

        virtual_axes = [
            VirtualAxis(
                "z_left",
                "z",
                lambda position: position,
                lambda position: position,
            ),
            VirtualAxis(
                "z_right",
                "z",
                lambda position: 100 - position,
                lambda position: 100 - position,
            ),
            VirtualAxis(
                "r_left",
                "a",
            ),
            VirtualAxis(
                "r_right",
                "b",
            ),
        ]

        return cls(initial_state, virtual_axes)

    def __record(self, action, **args):
        self.events.append(self.Event(action, args=args))

    def __reset(self):
        self.state_helper.set(self.initial_state)

    @override
    def gcode(self, command):
        self.__record("gcode", command=command)
        return ""

    @override
    def reset(self):
        self.__record(action="reset")
        self.__reset()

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
        self.state_helper.update(movement_enabled=True)

    @override
    def disable_movement(self):
        self.__record(action="disable_movement")
        self.state_helper.update(movement_enabled=False)

    @override
    def set_movement_speed(self, velocity_mm_s=None, acceleration_mm_s2=None):
        self.__record("set_movement_speed", velocity_mm_s=velocity_mm_s, acceleration_mm_s2=acceleration_mm_s2)

    @override
    def read_position(self):
        self.__record(action="read_position")
        state = self.state()
        return {name: axis.position for name, axis in state.axes.items() if axis.virtual is False}

    @override
    def home(self, axes):
        self.__record("home", axes=axes)
        axes_set = set(axes)
        for axis in self.virtual_axes:
            axis.apply_home(axes_set)
        self.state_helper.update_homed(axes_set)

    @override
    def safe_z(self):
        self.__record("safe_z")

    @override
    def move(self, axes):
        self.__record("move", axes={**axes})
        for axis in self.virtual_axes:
            axis.apply_move(axes)
        self.state_helper.update_reported_positions(axes)

    @override
    def finish_moves(self) -> None:
        self.__record("finish_moves")

    @override
    def set_light(self, which, r, g, b, a=255):
        self.__record("set_light", which=which, r=r, g=g, b=b, a=a)
        self.state_helper.update_light(which, r, g, b, a)

    @override
    def enable_pump(self, which):
        self.__record("enable_pump", which=which)
        self.state_helper.update_pump(which, enabled=True)

    @override
    def disable_pump(self, which):
        self.__record("disable_pump", which=which)
        self.state_helper.update_pump(which, enabled=False)

    @override
    def enable_valve(self, which):
        self.__record("enable_valve", which=which)
        self.state_helper.update_valve(which, enabled=True)

    @override
    def disable_valve(self, which):
        self.__record("disable_valve", which=which)
        self.state_helper.update_valve(which, enabled=False)

    @override
    def enable_vacuum(self, which):
        self.__record("enable_vacuum", which=which)
        self.state_helper.update_pump(which, enabled=True)
        self.state_helper.update_valve(which, enabled=True)

    @override
    def disable_vacuum(self, which):
        self.__record("disable_vacuum", which=which)
        self.state_helper.update_pump(which, enabled=False)
        self.state_helper.update_valve(which, enabled=False)

    @override
    def read_pressure(self, which):
        self.__record("read_pressure", which=which)
        return self.state().pressures[which]
