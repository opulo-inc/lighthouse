# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.common.jogger import IRobotXY
from glimmer.dogfood.framework import StateEnum
from glimmer.pnp.board_pose import BoardPose

from .workflows.measure_fiducial_workflow import (
    Fiducial,
    MeasureFiducialWorkflow,
    MeasureOptions,
    MeasureResult,
)


class IProvider(Protocol):
    def calculate_board_pose(self, board: Board, fiducial_measurements: Mapping[str, Vec2]) -> BoardPose: ...
    def create_fiducial_xy_robot(self) -> IRobotXY: ...
    def measure_board_fiducial(self, starting_position: Vec2, options: MeasureOptions) -> MeasureResult: ...
    def confirm_board(self, board: Board) -> None: ...


@dataclass(frozen=True, slots=True)
class Board:
    name: str
    fiducials: dict[str, Fiducial]
    rough_pose: BoardPose
    measured_pose: BoardPose | None = None


class State(StateEnum):
    INITIAL = enum.auto()
    CHECKING = enum.auto()
    PENDING = enum.auto()
    SKIPPED = enum.auto()
    CONFIRMED = enum.auto()


@dataclass(kw_only=True)
class CheckBoard(ChangeNotifier):
    IProvider = IProvider
    State = State

    provider: IProvider

    initial: Board

    pending: Board | None = field(init=False, default=None)
    confirmed: Board | None = field(init=False, default=None)

    state: State = field(init=False, default=State.INITIAL)
    check_fiducial_steps: dict[str, MeasureFiducialWorkflow] = field(init=False, default_factory=dict)
    confirmed_fiducials: dict[str, Fiducial] = field(init=False, default_factory=dict)

    @property
    def required(self) -> bool:
        return self.initial.measured_pose is None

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

        self.confirmed = self.initial

        self.provider.confirm_board(self.confirmed)

    @property
    def checking(self) -> bool:
        return self.state == State.CHECKING

    @property
    def fiducials(self) -> Mapping[str, Fiducial]:
        return self.initial.fiducials

    @notify_listeners
    def start(self):
        self.state = self.state.transition(State.INITIAL, State.CHECKING)

        robot = self.provider.create_fiducial_xy_robot()

        self.check_fiducial_steps = {
            fiducial.name: MeasureFiducialWorkflow(
                provider=_CheckFiducialProvider(host=self),
                initial=fiducial,
                robot=robot,
            )
            for fiducial in self.initial.fiducials.values()
        }

    @property
    def current_check_fiducial_step(self) -> None | MeasureFiducialWorkflow:
        if self.state != State.CHECKING:
            return None

        for check in self.check_fiducial_steps.values():
            if not check.confirmed:
                return check

        return None

    @notify_listeners
    def confirm_fiducial(self, fiducial: Fiducial):
        self.state.assert_in(State.CHECKING)
        self.confirmed_fiducials[fiducial.name] = fiducial

        if self.all_fiducials_confirmed:
            self.calculate_pose()

    @property
    def all_fiducials_confirmed(self) -> bool:
        return set(self.fiducials.keys()) == set(self.confirmed_fiducials.keys())

    @notify_listeners
    def calculate_pose(self):
        self.state = self.state.transition(State.CHECKING, State.PENDING)

        confirmed_fiducials = self.confirmed_fiducials
        fiducial_positions = {name: fid.position for name, fid in confirmed_fiducials.items()}

        pose = self.provider.calculate_board_pose(
            self.initial,
            fiducial_positions,
        )

        self.pending = replace(
            self.initial,
            measured_pose=pose,
            fiducials=confirmed_fiducials,
        )

    @notify_listeners
    def confirm(self):
        self.state = self.state.transition(
            State.PENDING,
            State.CONFIRMED,
            (self.pending is not None, "board pose must be calculated"),
        )
        assert self.pending is not None
        self.confirmed = self.pending

        self.provider.confirm_board(self.confirmed)

        return self.confirmed


@dataclass(kw_only=True, frozen=True, slots=True)
class _CheckFiducialProvider(MeasureFiducialWorkflow.IProvider):
    host: CheckBoard

    @override
    def measure_fiducial(self, starting_position, options):
        return self.host.provider.measure_board_fiducial(starting_position, options)

    @override
    def confirm_fiducial(self, confirmed: Fiducial):
        self.host.confirm_fiducial(confirmed)
