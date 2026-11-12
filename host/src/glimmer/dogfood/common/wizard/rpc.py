# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.schema import Schema

from . import model as m


class Wizard(Schema, frozen=True):
    name: str
    steps: Sequence[Step]
    state: m.State
    outcome: m.Outcome
    current_step: str | None
    is_cancelled: bool
    is_completed: bool
    is_done: bool

    @classmethod
    def from_model(cls, model: m.Wizard):
        current_step = model.current_step

        return cls(
            name=model.name,
            state=model.state,
            steps=[Step.from_model(model=step) for step in model.steps],
            outcome=model.outcome,
            current_step=current_step.name if current_step is not None else None,
            is_cancelled=model.is_cancelled,
            is_completed=model.is_completed,
            is_done=model.is_done,
        )


class Step(Schema, frozen=True):
    name: str
    state: m.StepState
    outcome: m.StepOutcome
    is_done: bool

    @classmethod
    def from_model(cls, model: m.Step):
        return cls.model_construct(
            name=model.name,
            state=model.state,
            outcome=model.outcome,
            is_done=model.is_done,
        )
