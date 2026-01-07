# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood2.app.preflight.check_board import model as check_board_model

from . import model as m


class CheckBoards(Schema, frozen=True):
    state: m.State

    current_check_board: str | None
    check_boards: Sequence[CheckBoard]

    is_optional: bool
    is_all_checks_done: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.CheckBoards):
        return cls.model_construct(
            state=check.state,
            current_check_board=check.current_check_board.name if check.current_check_board else None,
            check_boards=[CheckBoard.from_model(check) for check in check.check_boards],
            is_optional=check.is_optional,
            is_all_checks_done=check.is_all_checks_done,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


class CheckBoard(Schema, frozen=True):
    name: str
    position: Vec2
    rotation: Angle
    state: check_board_model.State
    num_fiducials: int
    is_optional: bool
    is_all_checks_done: bool
    is_ready_for_flight: bool
    has_calculated_pose: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.CheckBoard):
        return cls.model_construct(
            name=check.name,
            position=check.position,
            rotation=check.rotation,
            state=check.state,
            num_fiducials=len(check.check_fiducials),
            is_optional=check.is_optional,
            is_all_checks_done=check.is_all_checks_done,
            is_ready_for_flight=check.is_ready_for_flight,
            has_calculated_pose=check.calculated_pose is not None,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )


CheckBoard.model_rebuild()
CheckBoards.model_rebuild()
