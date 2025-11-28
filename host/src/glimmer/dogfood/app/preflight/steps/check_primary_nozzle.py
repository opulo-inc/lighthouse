# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.common.jogger import IRobotXYZ, JoggerXYZ
from glimmer.dogfood.app.preflight.types import ConfirmedNozzleXYZ, NozzleXYZ, PendingNozzleXYZ


class IProvider(Protocol):
    def clear_nozzle_rotation(self, nozzle: str): ...
    def save_primary_nozzle_offset(self, nozzle: str, offset_xy: Vec2): ...
    def create_primary_nozzle_robot(self, nozzle: str) -> IRobotXYZ: ...


class IRepository(Protocol):
    def save_confirmed_primary_nozzle(self, nozzle: ConfirmedNozzleXYZ): ...


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARING = enum.auto()
    PENDING = enum.auto()
    CONFIRMED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(kw_only=True)
class CheckPrimaryNozzle(ChangeNotifier):
    State = State
    IProvider = IProvider

    provider: IProvider = field(repr=False)
    repository: IRepository | None = field(default=None, repr=False)
    required: bool = field(default=True, repr=False)

    initial: NozzleXYZ = field(repr=False)

    state: State = field(default=State.INITIAL, init=False)
    pending: PendingNozzleXYZ = field(init=False, repr=False)
    confirmed: ConfirmedNozzleXYZ | None = field(default=None, init=False, repr=False)
    jogger: JoggerXYZ = field(init=False, repr=False)

    def __post_init__(self):
        self.pending = self.initial.as_pending()

        robot = self.provider.create_primary_nozzle_robot(self.initial.name)
        self.jogger = JoggerXYZ(name=f"nozzle:{self.initial.name}:xyz", robot=robot)

    @property
    def nozzle_name(self) -> str:
        return self.initial.name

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
        self.state = self.state.transition(State.INITIAL, State.PREPARING)
        self.notify_listeners()

        self.provider.clear_nozzle_rotation(self.nozzle_name)
        self.jogger.move(self.pending.position, save=True)

        self.state = self.state.transition(State.PREPARING, State.PENDING)

    def adjust_position(self, xyz: Vec3):
        self.state.assert_in(State.PENDING)

        self.jogger.move(xyz)
        self.pending = self.pending.with_position(self.jogger.position)

    def confirm(self):
        self.state = self.state.transition(State.PENDING, State.CONFIRMED)
        confirmed = self._finish()
        self.provider.save_primary_nozzle_offset(confirmed.name, confirmed.offset.xy)

    def _finish(self):
        self.confirmed = self.pending.as_confirmed()

        if self.repository is not None:
            self.repository.save_confirmed_primary_nozzle(self.confirmed)

        return self.confirmed
