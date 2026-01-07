# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from glimmer.common.schema import Schema

from . import model as m


class Preflight(Schema, frozen=True):
    current_step: str | None
    steps: Sequence[StepRecord]
    was_cancelled: bool

    @classmethod
    def from_model(cls, model: m.Preflight):
        current_step = model.current_step

        return cls.model_construct(
            current_step=current_step.name if current_step is not None else None,
            steps=[
                StepRecord.from_model(
                    model=step,
                    is_current=step is current_step,
                )
                for step in model.step_records
            ],
            was_cancelled=model.was_cancelled,
        )


class StepRecord(Schema, frozen=True):
    name: str
    state: Literal["not_started", "in_progress", "skipped", "completed"]

    @classmethod
    def from_model(cls, model: m.StepRecord, *, is_current: bool):
        if is_current:
            state = "in_progress"
        else:
            state = model.state

        return cls.model_construct(
            name=model.name,
            state=state,
        )


Preflight.model_rebuild()
StepRecord.model_rebuild()
