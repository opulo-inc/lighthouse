# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.schema import Schema
from glimmer.dogfood2.app.preflight import feeder

from . import model as m


class Check(Schema, frozen=True):
    state: m.State
    current_feeder: str | None
    feeders: Sequence[feeder.schema.Check]
    is_optional: bool
    is_all_checks_done: bool
    is_ready_for_flight: bool

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.Check):
        return cls.model_construct(
            state=check.state,
            current_check_feeder=check.current_feeder.name if check.current_feeder else None,
            check_feeders=[feeder.schema.Check.from_model(feeder_) for feeder_ in check.feeders],
            is_optional=check.is_optional,
            is_all_checks_done=check.is_all_checks_done,
            is_ready_for_flight=check.is_ready_for_flight,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )
