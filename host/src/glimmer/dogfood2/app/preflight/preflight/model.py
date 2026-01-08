# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood2.app.job.models import Job
from glimmer.dogfood2.app.preflight import (
    boards,
    bottom_camera,
    feeders,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood2.app.preflight.common.check_model import BaseCheckModel

type Steps = (
    boards.Check
    | bottom_camera.Check
    | feeders.Check
    | mechanical_home.Check
    | primary_nozzle.Check
    | review.Review
    | secondary_nozzle.Check
    | visual_home.Check
)


def create_default_step_records():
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
    job: Final[Job]
    step_records: Final[Sequence[StepRecord]] = field(default_factory=create_default_step_records)
    was_cancelled: bool = field(init=False, default=False)

    mechanical_home: mechanical_home.Check = field(init=False, default_factory=mechanical_home.Check)
    visual_home: visual_home.Check = field(init=False, default_factory=visual_home.Check)
    primary_nozzle: primary_nozzle.Check = field(init=False, default_factory=primary_nozzle.Check)
    bottom_camera: bottom_camera.Check = field(init=False, default_factory=bottom_camera.Check)
    secondary_nozzle: secondary_nozzle.Check = field(init=False, default_factory=secondary_nozzle.Check)
    feeders: feeders.Check = field(init=False)
    boards: boards.Check = field(init=False)
    review: review.Review = field(init=False)

    def __post_init__(self):
        for step in self.step_records:
            step.parent = self

        self.feeders = feeders.Check.create(self.job.feeders_for_preflight)
        self.boards = boards.Check.create(self.job.enabled_boards)
        self.review = review.Review(job=self.job)

    @property
    def is_done(self) -> bool:
        return all(step.is_done for step in self.step_records)

    @property
    def current_step(self) -> StepRecord | None:
        for step in self.step_records:
            if not step.is_done:
                return step
        return None

    def cancel(self):
        if self.was_cancelled:
            return

        self.was_cancelled = True

        for step in self.step_records:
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

    # TODO: With an explicit save() point in the repository, is this needed?
    def observe(self, model: BaseCheckModel):
        model.on_start.add_listener(self.handle_start)
        model.on_done.add_listener(self.handle_done)
