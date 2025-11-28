# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common import logging
from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.common.jogger import IRobotXY
from glimmer.dogfood.app.preflight.steps.measure_fiducial_workflow import (
    MeasureFiducialWorkflow,
)
from glimmer.dogfood.app.preflight.types import (
    Board,
    ConfirmedBoard,
    ConfirmedFiducial,
    Fiducial,
    PendingBoard,
    PosedBoard,
)


class IProvider(MeasureFiducialWorkflow.IProvider, Protocol):
    def create_fiducial_xy_robot(self) -> IRobotXY: ...


class IRepository(Protocol):
    def save_confirmed_board(self, board: ConfirmedBoard) -> None: ...


class State(StateEnum):
    INITIAL = enum.auto()
    PENDING = enum.auto()
    POSED = enum.auto()
    SKIPPED = enum.auto()
    CONFIRMED = enum.auto()


@dataclass(kw_only=True)
class CheckBoard(ChangeNotifier):
    IProvider = IProvider
    State = State

    provider: IProvider = field(repr=False)
    repository: IRepository | None = field(default=None, repr=False)

    initial: Board = field(repr=False)

    state: State = field(default=State.INITIAL, init=False)
    pending: PendingBoard = field(init=False, repr=False)
    posed: PosedBoard | None = field(default=None, init=False, repr=False)
    confirmed: ConfirmedBoard | None = field(default=None, init=False, repr=False)

    checks: dict[str, MeasureFiducialWorkflow] = field(default_factory=dict, init=False, repr=False)

    log: logging.Logger = field(default_factory=lambda: logging.prefix("check_board"), init=False, repr=False)

    def __post_init__(self):
        self.pending = self.initial.as_pending()

    @property
    def required(self) -> bool:
        return self.initial.has_pose

    @property
    def completed(self) -> bool:
        return self.state in (State.SKIPPED, State.CONFIRMED)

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
        self._finish(self.initial)

    @property
    def checking(self) -> bool:
        return self.state == State.PENDING

    @property
    def fiducials(self) -> Mapping[str, Fiducial]:
        return self.initial.fiducials

    @property
    def confirmed_fiducials(self) -> Mapping[str, ConfirmedFiducial]:
        return self.pending.fiducials

    @notify_listeners
    def start(self):
        self.state = self.state.transition(State.INITIAL, State.PENDING)

        robot = self.provider.create_fiducial_xy_robot()

        self.checks = {
            fiducial.name: MeasureFiducialWorkflow(
                provider=self.provider,
                repository=self,
                initial=fiducial,
                robot=robot,
            )
            for fiducial in self.fiducials.values()
        }

    @property
    def current_check_fiducial_step(self) -> None | MeasureFiducialWorkflow:
        if self.state != State.PENDING:
            return None

        for check in self.checks.values():
            if not check.confirmed:
                return check

        return None

    @notify_listeners
    def save_confirmed_fiducial(self, fiducial: ConfirmedFiducial):
        self.state.assert_in(State.PENDING)

        self.pending = self.pending.add_confirmed_fiducial(fiducial)

        if self.pending.has_confirmed_all_fiducials:
            self.calculate_pose()

    @notify_listeners
    def calculate_pose(self):
        self.state = self.state.transition(
            State.PENDING,
            State.POSED,
            (self.pending.can_calculate_pose, "must have enough fiducials to calculate pose"),
        )
        self.posed = self.pending.as_posed_with_calculated_pose()
        self.log.info(
            "calculated board pose",
            board=self.posed.name,
            world_position=self.posed.pose.world_position,
            world_rotation=self.posed.pose.world_rotation,
        )

    @notify_listeners
    def confirm(self):
        self.state = self.state.transition(
            State.POSED,
            State.CONFIRMED,
            (self.posed is not None, "board pose must be calculated"),
        )
        assert self.posed is not None

        self.log.info("confirmed board pose", board=self.posed.name, pose=self.posed.pose)

        return self._finish(self.posed)

    def _finish(self, board: Board | PosedBoard) -> ConfirmedBoard:
        self.confirmed = board.as_confirmed()

        if self.repository is not None:
            self.repository.save_confirmed_board(self.confirmed)

        return self.confirmed
