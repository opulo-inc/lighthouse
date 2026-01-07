# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood2.app.preflight import fiducial

from . import model as m


class Check(Schema, frozen=True):
    state: m.State

    current_board: str | None
    boards: Sequence[BoardCheckWithoutFiducials]

    is_optional: bool
    is_all_boards_done: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.Check):
        return cls(
            state=check.state,
            current_board=check.current_board.name if check.current_board else None,
            boards=[BoardCheckWithoutFiducials.from_model(check) for check in check.boards],
            is_optional=check.is_optional,
            is_all_boards_done=check.is_all_boards_done,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


class BoardCheckWithoutFiducials(Schema, frozen=True):
    name: str
    position: Vec2
    rotation: Angle
    state: m.BoardState

    num_fiducials: int

    is_optional: bool
    is_all_fiducials_done: bool
    is_ready_for_flight: bool
    has_calculated_pose: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.BoardCheck):
        return cls(
            name=check.name,
            position=check.position,
            rotation=check.rotation,
            state=check.state,
            num_fiducials=len(check.fiducials),
            is_optional=check.is_optional,
            is_all_fiducials_done=check.is_all_fiducials_done,
            is_ready_for_flight=check.is_ready_for_flight,
            has_calculated_pose=check.calculated_pose is not None,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


class BoardCheck(Schema, frozen=True):
    name: str
    position: Vec2
    rotation: Angle

    state: m.BoardState
    current_fiducial: str | None
    fiducials: Sequence[fiducial.schema.Check]

    is_optional: bool
    is_all_fiducials_done: bool
    is_ready_for_flight: bool
    has_calculated_pose: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.BoardCheck):
        return cls(
            name=check.name,
            position=check.position,
            rotation=check.rotation,
            state=check.state,
            current_fiducial=check.current_fiducial.name if check.current_fiducial else None,
            fiducials=[fiducial.schema.Check.from_model(fiducial_) for fiducial_ in check.fiducials],
            is_optional=check.is_optional,
            is_all_fiducials_done=check.is_all_fiducials_done,
            is_ready_for_flight=check.is_ready_for_flight,
            has_calculated_pose=check.calculated_pose is not None,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


BoardCheckWithoutFiducials.model_rebuild()
BoardCheck.model_rebuild()
Check.model_rebuild()
