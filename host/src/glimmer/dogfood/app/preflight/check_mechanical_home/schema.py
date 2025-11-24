# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.framework.schema import Err, Ok, Result, Schema, create_result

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
    result: Result[None] | None

    @classmethod
    def from_model(cls, model: m.CheckMechanicalHome):
        return cls.model_construct(
            is_optional=model.is_optional,
            was_skipped=model.was_skipped,
            state=model.state,
            result=create_result(model.result) if model.result is not None else None,
        )
