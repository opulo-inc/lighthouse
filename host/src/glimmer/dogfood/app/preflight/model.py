# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.job.models import Job
from glimmer.dogfood.app.preflight import (
    boards,
    bottom_camera,
    feeders,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)

type Step = (
    boards.Check
    | bottom_camera.Check
    | feeders.Check
    | mechanical_home.Check
    | primary_nozzle.Check
    | review.Check
    | secondary_nozzle.Check
    | visual_home.Check
)


class Outcome(StateEnum):
    NOT_DONE = enum.auto()
    COMPLETED = enum.auto()
    CANCELLED = enum.auto()


@dataclass(kw_only=True, slots=True, repr=False)
class Preflight:
    job: Final[Job]

    outcome: Outcome = field(init=False, default=Outcome.NOT_DONE)

    mechanical_home: mechanical_home.Check = field(init=False, default_factory=mechanical_home.Check)
    visual_home: visual_home.Check = field(init=False, default_factory=visual_home.Check)
    primary_nozzle: primary_nozzle.Check = field(init=False, default_factory=primary_nozzle.Check)
    bottom_camera: bottom_camera.Check = field(init=False, default_factory=bottom_camera.Check)
    secondary_nozzle: secondary_nozzle.Check = field(init=False, default_factory=secondary_nozzle.Check)
    feeders: feeders.Check = field(init=False)
    boards: boards.Check = field(init=False)
    review: review.Check = field(init=False)

    def __post_init__(self):
        self.feeders = feeders.Check.create(self.job.feeders_for_preflight)
        self.boards = boards.Check.create(self.job.enabled_boards)
        self.review = review.Check(job=self.job)

    @property
    def steps(self) -> Iterable[Step]:
        yield self.mechanical_home
        yield self.visual_home
        yield self.primary_nozzle
        yield self.bottom_camera
        yield self.secondary_nozzle
        yield self.feeders
        yield self.boards
        yield self.review

    @property
    def is_cancelled(self) -> bool:
        return self.outcome == Outcome.CANCELLED

    @property
    def is_completed(self) -> bool:
        return self.outcome == Outcome.COMPLETED

    @property
    def is_done(self) -> bool:
        return self.is_cancelled or self.is_completed

    @property
    def is_all_steps_done(self) -> bool:
        return all(step.is_done for step in self.steps)

    @property
    def current_step(self) -> Step | None:
        if self.is_done:
            return None

        for step in self.steps:
            if not step.is_done:
                return step

        return None

    def try_complete(self):
        if not self.is_all_steps_done:
            return False

        if self.is_done:
            return False

        self.complete()

        return True

    def complete(self):
        self.outcome = self.outcome.transition(
            Outcome.NOT_DONE,
            Outcome.COMPLETED,
            (self.is_all_steps_done, "all steps must be done to complete preflight"),
        )

    def cancel(self):
        self.outcome = self.outcome.transition(
            Outcome.NOT_DONE,
            Outcome.CANCELLED,
        )


class IReader(Protocol):
    def get(self) -> Preflight: ...


class IWriter(IReader, Protocol):
    def save(self, value: Preflight) -> Preflight: ...
