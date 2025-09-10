# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field, replace
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import IRobotXYZ, JoggerXYZ
from glimmer.dogfood.framework import StateEnum


class IProvider(Protocol):
    def fallback_feeder_pick_location(self) -> Vec3: ...
    def create_nozzle_xyz_robot(self, nozzle: str) -> IRobotXYZ: ...
    def check_feeder_present(self, feeder: str) -> bool: ...
    def confirm_feeder(self, feeder: Feeder) -> None: ...


@dataclass(frozen=True, slots=True)
class Feeder:
    name: str
    nozzle: str
    present: bool
    position: Vec3 | None
    part: str

    @property
    def is_ready(self) -> bool:
        return self.present and self.position is not None


class State(StateEnum):
    INITIAL = enum.auto()
    """Presence not yet checked"""

    CHECKING_PRESENCE = enum.auto()
    """Checking that the feeder is present"""

    NOT_PRESENT = enum.auto()
    """Checked presence but not present"""

    PRESENT = enum.auto()
    """Present but not yet moved to xyz"""

    PENDING = enum.auto()
    """Present but the pick xyz has not be confirmed"""

    CONFIRMED = enum.auto()
    """Present and the pick xyz has been confirmed"""

    SKIPPED = enum.auto()


@dataclass(kw_only=True)
class CheckFeeder(ChangeNotifier):
    IProvider = IProvider
    State = State

    provider: IProvider

    initial: Feeder

    state: State = field(init=False, default=State.INITIAL)
    pending: Feeder = field(init=False)
    confirmed: Feeder | None = field(init=False, default=None)
    jogger: JoggerXYZ = field(init=False, repr=False)

    def __post_init__(self):
        self.pending = self.initial
        self.jogger = JoggerXYZ(
            name=f"feeder:{self.initial.name}:xyz",
            robot=self.provider.create_nozzle_xyz_robot(self.initial.nozzle),
        )

    @property
    def required(self) -> bool:
        return not self.initial.is_ready

    @property
    def completed(self) -> bool:
        return self.state in (State.CONFIRMED, State.SKIPPED)

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )

        self.confirmed = self.initial

        self.provider.confirm_feeder(self.pending)

    @notify_listeners
    def start(self):
        self.state.assert_in(State.INITIAL)
        self.check_presence()

    @notify_listeners
    def check_presence(self):
        self.state = self.state.transition((State.INITIAL, State.PRESENT, State.NOT_PRESENT), State.CHECKING_PRESENCE)
        self.notify_listeners()

        present = self.provider.check_feeder_present(self.initial.name)

        self.pending = replace(self.pending, present=present)

        if present:
            self.state = State.PRESENT
        else:
            self.state = State.NOT_PRESENT

    @notify_listeners
    def confirm_present(self):
        self.state = self.state.transition(State.PRESENT, State.PENDING)

        initial = (
            self.initial.position
            if self.initial.position is not None
            else self.provider.fallback_feeder_pick_location()
        )

        self.jogger.move(initial, save=True)

    @notify_listeners
    def adjust_position(self, xyz: Vec3):
        self.state.assert_in(State.PENDING)

        self.jogger.move(xyz)

        self.pending = replace(self.pending, position=xyz)

    @notify_listeners
    def confirm_position(self) -> Feeder:
        self.state = self.state.transition(State.PENDING, State.CONFIRMED)

        confirmed = self.confirmed = self.pending

        self.provider.confirm_feeder(confirmed)

        return confirmed
