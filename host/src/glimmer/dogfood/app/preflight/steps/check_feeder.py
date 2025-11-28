# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.common.jogger import IRobotXYZ, JoggerXYZ
from glimmer.dogfood.app.preflight.types import ConfirmedFeeder, Feeder, PresentFeeder


class IProvider(Protocol):
    def fallback_feeder_pick_xyz(self) -> Vec3: ...
    def create_feeder_pick_xyz_robot(self, nozzle: str) -> IRobotXYZ: ...
    def check_feeder_present(self, feeder: str) -> bool: ...
    def save_feeder_pick_xyz(self, feeder: str, pick_xyz: Vec3): ...


class IRepository(Protocol):
    def save_confirmed_feeder(self, feeder: ConfirmedFeeder) -> None: ...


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

    provider: IProvider = field(repr=False)
    repository: IRepository | None = field(default=None)

    initial: Feeder = field(repr=False)
    present: PresentFeeder | None = field(default=None, repr=False)

    state: State = field(default=State.INITIAL, init=False)
    confirmed: ConfirmedFeeder | None = field(default=None, init=False, repr=False)
    jogger: JoggerXYZ = field(init=False, repr=False)

    def __post_init__(self):
        self.jogger = JoggerXYZ(
            name=f"feeder:{self.initial.name}:xyz",
            robot=self.provider.create_feeder_pick_xyz_robot(self.initial.nozzle),
        )

    @property
    def required(self) -> bool:
        return self.present is None or self.present.position is None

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
        self._finish()

    @notify_listeners
    def start(self):
        self.state.assert_in(State.INITIAL)
        self.check_presence()

    @notify_listeners
    def check_presence(self):
        self.state = self.state.transition((State.INITIAL, State.PRESENT, State.NOT_PRESENT), State.CHECKING_PRESENCE)

        self.notify_listeners()

        is_present = self.provider.check_feeder_present(self.initial.name)

        if is_present:
            self.state = State.PRESENT
            self.present = self.initial.as_present()
        else:
            self.state = State.NOT_PRESENT
            self.present = None

    @notify_listeners
    def confirm_present(self):
        self.state = self.state.transition(State.PRESENT, State.PENDING)
        assert self.present is not None

        position = self.present.position or self.present.initial.position or self.provider.fallback_feeder_pick_xyz()

        self.present = self.present.with_position(position)
        self.jogger.move(position, save=True)

    @notify_listeners
    def adjust_position(self, xyz: Vec3):
        self.state.assert_in(State.PENDING)
        assert self.present is not None

        self.jogger.move(xyz)

        self.present = self.present.with_position(xyz)

    @notify_listeners
    def confirm_position(self) -> ConfirmedFeeder:
        self.state = self.state.transition(State.PENDING, State.CONFIRMED)
        return self._finish()

    def _finish(self) -> ConfirmedFeeder:
        assert self.present is not None

        self.confirmed = self.present.as_confirmed()

        self.provider.save_feeder_pick_xyz(self.confirmed.name, self.confirmed.position)

        if self.repository is not None:
            self.repository.save_confirmed_feeder(self.confirmed)

        return self.confirmed
