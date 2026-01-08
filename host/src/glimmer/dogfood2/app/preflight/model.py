# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final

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


@dataclass(kw_only=True, slots=True)
class Preflight:
    job: Final[Job]
    was_cancelled: bool = field(init=False, default=False)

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
    def is_done(self) -> bool:
        return all(step.is_done for step in self.steps)

    @property
    def current_step(self) -> Step | None:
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
