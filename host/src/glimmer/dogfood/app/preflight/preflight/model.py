# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.common.check_model import BaseCheckModel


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
        if self.was_cancelled:
            return

        self.was_cancelled = True

        for step in self.steps:
            step.cancel()


@dataclass(kw_only=True, slots=True)
class StepRecord:
    class State(StateEnum):
        NOT_STARTED = enum.auto()
        STARTED = enum.auto()
        COMPLETED = enum.auto()
        SKIPPED = enum.auto()
        CANCELLED = enum.auto()

    name: str
    state: State = field(default=State.NOT_STARTED)

    # NOTE: This is set by Parent's __post_init__
    parent: Preflight = field(init=False)

    @property
    def is_done(self) -> bool:
        return self.state in (self.State.COMPLETED, self.State.SKIPPED, self.State.CANCELLED)

    def start(self):
        self.state = self.State.STARTED

    def complete(self):
        self.state = self.State.COMPLETED

    def skip(self):
        self.state = self.State.SKIPPED

    def cancel(self):
        self.state = self.State.CANCELLED
        self.parent.cancel()

    def handle_start(self, model: BaseCheckModel):
        self.start()

    def handle_done(self, model: BaseCheckModel):
        if model.was_cancelled:
            self.cancel()
        if model.was_completed:
            self.complete()
        if model.was_skipped:
            self.skip()

    def observe(self, model: BaseCheckModel):
        model.on_start.add_listener(self.handle_start)
        model.on_done.add_listener(self.handle_done)
