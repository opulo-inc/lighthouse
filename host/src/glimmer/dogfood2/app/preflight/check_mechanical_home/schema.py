# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from loglady import CapturedException

from glimmer.common.result import Err, Ok, Result, map_either
from glimmer.common.schema import Schema

from . import model as m

__all__ = [
    "CheckMechanicalHome",
    "Err",
    "Ok",
    "Result",
]


class CheckMechanicalHome(Schema, frozen=True):
    is_optional: bool
    was_skipped: bool
    state: m.State
    result: Result[None, CapturedException] | None

    was_started: bool
    was_completed: bool
    was_skipped: bool
    was_cancelled: bool
    is_done: bool

    @classmethod
    def from_model(cls, check: m.CheckMechanicalHome):
        return cls.model_construct(
            is_optional=check.is_optional,
            state=check.state,
            result=map_either(
                check.result, lambda value: value, lambda error: CapturedException.create(error, stack_limit=5)
            )
            if check.result is not None
            else None,
            was_started=check.was_started,
            was_completed=check.was_completed,
            was_skipped=check.was_skipped,
            was_cancelled=check.was_cancelled,
            is_done=check.is_done,
        )
