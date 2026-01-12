# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final, Literal

from glimmer.common.schema import Schema
from glimmer.dogfood2.common.rpc import controller, method

from . import model as m
from .repository import Repository


@controller(prefix="preflight")
@dataclass(kw_only=True, slots=True, frozen=True)
class PreflightRPC:
    repository: Final[Repository]

    @method
    def get(self) -> Preflight:
        preflight = self.repository.get()
        return Preflight.from_model(preflight)

    @method
    def cancel(self) -> None:
        preflight = self.repository.get()
        preflight.cancel()
        self.repository.save()


class Preflight(Schema, frozen=True):
    current_step: str | None
    steps: Sequence[Step]
    outcome: m.Outcome
    is_cancelled: bool
    is_completed: bool
    is_done: bool

    @classmethod
    def from_model(cls, model: m.Preflight):
        current_step = model.current_step

        return cls(
            current_step=current_step.NAME if current_step is not None else None,
            steps=[
                Step.from_model(
                    model=step,
                    is_current=step is current_step,
                )
                for step in model.steps
            ],
            outcome=model.outcome,
            is_cancelled=model.is_cancelled,
            is_completed=model.is_completed,
            is_done=model.is_done,
        )


class Step(Schema, frozen=True):
    name: str
    state: Literal["not_started", "in_progress", "skipped", "completed"]

    @classmethod
    def from_model(cls, model: m.Step, *, is_current: bool):
        if is_current:
            state = "in_progress"
        else:
            state = model.outcome

        return cls.model_construct(
            name=model.NAME,
            state=state,
        )


Preflight.model_rebuild()
Step.model_rebuild()
