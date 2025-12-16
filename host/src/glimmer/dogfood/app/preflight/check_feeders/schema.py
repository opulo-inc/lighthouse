# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.schema import Schema
from glimmer.dogfood.app.preflight.check_feeder.schema import CheckFeeder

from . import model as m


class CheckFeeders(Schema, frozen=True):
    state: m.State
    current_check_feeder: str | None
    check_feeders: Sequence[CheckFeeder]
    was_skipped: bool
    is_optional: bool
    is_all_checks_done: bool
    is_ready_for_flight: bool

    @classmethod
    def from_model(cls, checks: m.CheckFeeders):
        return cls.model_construct(
            state=checks.state,
            current_check_feeder=checks.current_check_feeder.name if checks.current_check_feeder else None,
            check_feeders=[CheckFeeder.from_model(check) for check in checks.check_feeders],
            was_skipped=checks.was_skipped,
            is_optional=checks.is_optional,
            is_all_checks_done=checks.is_all_checks_done,
            is_ready_for_flight=checks.is_ready_for_flight,
        )
