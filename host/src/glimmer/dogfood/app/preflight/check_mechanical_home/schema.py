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

    @classmethod
    def from_model(cls, model: m.CheckMechanicalHome):
        return cls.model_construct(
            is_optional=model.is_optional,
            was_skipped=model.was_skipped,
            state=model.state,
            result=map_either(
                model.result, lambda value: value, lambda error: CapturedException.create(error, stack_limit=5)
            )
            if model.result is not None
            else None,
        )
