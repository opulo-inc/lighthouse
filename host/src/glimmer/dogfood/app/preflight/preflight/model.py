# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver


def create_default_steps():
    return (
        StepRecord(name="check_mechanical_home"),
        StepRecord(name="check_visual_home"),
        StepRecord(name="check_primary_nozzle"),
        StepRecord(name="check_bottom_camera"),
        StepRecord(name="check_secondary_nozzle"),
        StepRecord(name="check_feeders"),
        StepRecord(name="check_boards"),
        StepRecord(name="review"),
    )


@dataclass(kw_only=True, slots=True)
class Preflight:
    steps: Final[Sequence[StepRecord]] = field(default_factory=create_default_steps)
    was_cancelled: bool = field(init=False, default=False)

    def __post_init__(self):
        for step in self.steps:
            step.parent = self

    @property
    def is_done(self) -> bool:
        return all(step.is_done for step in self.steps)

    @property
    def current_step(self) -> StepRecord | None:
        for step in self.steps:
            if not step.is_done:
                return step
        return None

    def cancel(self):
        self.was_cancelled = True


@dataclass(kw_only=True, slots=True)
class StepRecord:
    class State(StateEnum):
        NOT_STARTED = enum.auto()
        COMPLETED = enum.auto()
        SKIPPED = enum.auto()
        CANCELLED = enum.auto()

    name: str
    state: State = field(default=State.NOT_STARTED)

    # NOTE: This is set by Parent's __post_init__
    parent: Preflight = field(init=False)

    @property
    def is_done(self):
        return self.state != self.State.NOT_STARTED

    def create_observer(self) -> StepObserver:
        return StepObserver(step=self)

    def complete(self):
        self.state = self.State.COMPLETED

    def skip(self):
        self.state = self.State.SKIPPED

    def cancel(self):
        self.state = self.State.CANCELLED
        self.parent.cancel()


@dataclass(kw_only=True, slots=True, frozen=True)
class StepObserver(IStepObserver):
    step: StepRecord

    @override
    def on_skip(self):
        self.step.skip()

    @override
    def on_complete(self):
        self.step.complete()

    @override
    def on_cancel(self):
        self.step.cancel()
