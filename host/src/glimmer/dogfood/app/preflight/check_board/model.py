# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.job.models import Board
from glimmer.dogfood.app.preflight.check_fiducial import CheckFiducial
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver
from glimmer.pnp.board_pose import BoardPose


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    CHECKING_FIDUCIALS = enum.auto()
    """An individual fiducial is being checked"""

    READY = enum.auto()
    """All fiducials have been checked and are ready for operator confirmation, or the board was previously checked"""

    DONE = enum.auto()


@dataclass(kw_only=True, slots=True)
class CheckBoard:
    board: Final[Board]

    step_observer: IStepObserver | None = None

    state: State = field(init=False, default=State.INITIAL)
    check_fiducials: Sequence[CheckFiducial] = field(init=False)
    calculated_pose: BoardPose | None = field(init=False, default=None)

    was_skipped: bool = field(init=False, default=False)
    is_optional: bool = field(init=False, default=False)

    def __post_init__(self):
        if self.is_ready_for_flight:
            self.state = State.READY
            self.is_optional = True

        self.check_fiducials = []
        for fiducial in self.board.fiducials_for_preflight:
            check = CheckFiducial(fiducial=fiducial)
            check.step_observer = _CheckFiducialStepObserver(
                parent=self,
                check=check,
            )
            self.check_fiducials.append(check)

    @property
    def name(self) -> str:
        return self.board.name

    @property
    def position(self):
        pose = self.calculated_pose or self.board.pose
        return pose.world_position

    @property
    def rotation(self):
        pose = self.calculated_pose or self.board.pose
        return pose.world_rotation

    @property
    def is_done(self) -> bool:
        return self.state == State.DONE

    @property
    def is_ready_for_flight(self) -> bool:
        return self.board.is_ready_for_flight

    @property
    def is_all_checks_done(self) -> bool:
        return all(check.is_done for check in self.check_fiducials)

    @property
    def is_checking_fiducials(self) -> bool:
        return self.state == State.CHECKING_FIDUCIALS

    @property
    def current_check_fiducial(self) -> CheckFiducial | None:
        if not self.is_checking_fiducials:
            return None

        for check in self.check_fiducials:
            if not check.is_done:
                return check

        return None

    def start_checking_fiducials(self):
        self.state = State.CHECKING_FIDUCIALS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False

    def handle_check_fiducial_cancelled(self, check: CheckFiducial):
        # TODO: Cancel self
        pass

    def handle_check_fiducial_complete(self, check: CheckFiducial):
        if self.state == State.CHECKING_FIDUCIALS and self.is_all_checks_done:
            self.finish_checking_fiducials()

    def handle_check_fiducial_skipped(self, check: CheckFiducial):
        self.handle_check_fiducial_complete(check)

    def finish_checking_fiducials(self):
        self.state = self.state.transition(
            ...,
            State.READY,
            (self.is_all_checks_done, "all checks must be complete"),
        )

        self.calculated_pose = self.board.calculate_pose()

    def confirm(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (
                self.calculated_pose is not None,
                "must have a calculated pose",
            ),
        )

        assert self.calculated_pose is not None

        self.board.pose = self.calculated_pose
        self.board.is_pose_confirmed = True

        if self.step_observer:
            self.step_observer.on_complete()

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )

        self.was_skipped = True
        self.board.is_pose_confirmed = True

        if self.step_observer:
            self.step_observer.on_skip()


@dataclass(kw_only=True, slots=True, frozen=True)
class _CheckFiducialStepObserver(IStepObserver):
    parent: CheckBoard
    check: CheckFiducial

    @override
    def on_cancel(self):
        self.parent.handle_check_fiducial_cancelled(self.check)

    @override
    def on_skip(self):
        self.parent.handle_check_fiducial_skipped(self.check)

    @override
    def on_complete(self):
        self.parent.handle_check_fiducial_complete(self.check)
