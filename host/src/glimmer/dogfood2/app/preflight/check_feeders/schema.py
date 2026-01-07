# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.schema import Schema
from glimmer.dogfood2.app.preflight.check_feeder.schema import CheckFeeder

from . import model as m


class CheckFeeders(Schema, frozen=True):
    state: m.State
    current_check_feeder: str | None
    check_feeders: Sequence[CheckFeeder]
    is_optional: bool
    is_all_checks_done: bool
    is_ready_for_flight: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.CheckFeeders):
        return cls.model_construct(
            state=check.state,
            current_check_feeder=check.current_check_feeder.name if check.current_check_feeder else None,
            check_feeders=[CheckFeeder.from_model(check_feeder) for check_feeder in check.check_feeders],
            is_optional=check.is_optional,
            is_all_checks_done=check.is_all_checks_done,
            is_ready_for_flight=check.is_ready_for_flight,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )
