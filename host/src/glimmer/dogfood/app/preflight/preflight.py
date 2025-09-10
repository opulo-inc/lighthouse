# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Top-level domain model for Preflight."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from glimmer.common.change_notifier import ChangeNotifier

from .check_boards import CheckBoards
from .check_bottom_camera import CheckBottomCamera
from .check_feeders import CheckFeeders
from .check_mechanical_home import CheckMechanicalHome
from .check_primary_nozzle import CheckPrimaryNozzle
from .check_secondary_nozzle import CheckSecondaryNozzle
from .check_visual_home import CheckVisualHome
from .provider import IProvider
from .review_preflight import ReviewPreflight

type Step = (
    CheckMechanicalHome
    | CheckVisualHome
    | CheckPrimaryNozzle
    | CheckBottomCamera
    | CheckSecondaryNozzle
    | CheckFeeders
    | CheckBoards
    | ReviewPreflight
)


@dataclass(kw_only=True)
class Preflight(ChangeNotifier):
    provider: IProvider = field(repr=False)

    mechanical_home: CheckMechanicalHome = field(init=False)
    visual_home: CheckVisualHome = field(init=False)
    primary_nozzle: CheckPrimaryNozzle = field(init=False)
    bottom_camera: CheckBottomCamera = field(init=False)
    secondary_nozzle: CheckSecondaryNozzle = field(init=False)
    feeders: CheckFeeders = field(init=False)
    boards: CheckBoards = field(init=False)
    review: ReviewPreflight = field(init=False)

    def __post_init__(self):
        self.mechanical_home = CheckMechanicalHome(provider=self.provider)
        self.visual_home = CheckVisualHome(provider=self.provider)
        self.primary_nozzle = CheckPrimaryNozzle(provider=self.provider)
        self.bottom_camera = CheckBottomCamera(provider=self.provider)
        self.secondary_nozzle = CheckSecondaryNozzle(provider=self.provider)
        self.feeders = CheckFeeders(provider=self.provider)
        self.boards = CheckBoards(provider=self.provider)
        self.review = ReviewPreflight(
            provider=self.provider,
            feeders=self.feeders.confirmed_feeders,
            boards=self.boards.confirmed_boards,
        )

        for step in self.steps.values():
            step.add_listener(self.notify_listeners)

    @property
    def completed(self) -> bool:
        return all(step.completed for step in self.steps.values())

    @property
    def steps(self) -> Mapping[str, Step]:
        return {
            "mechanical_home": self.mechanical_home,
            "visual_home": self.visual_home,
            "primary_nozzle": self.primary_nozzle,
            "bottom_camera": self.bottom_camera,
            "secondary_nozzle": self.secondary_nozzle,
            "feeders": self.feeders,
            "boards": self.boards,
            "review": self.review,
        }

    @property
    def current_step(self) -> Step | None:
        if (name := self.current_step_name) is None:
            return None

        return self.steps[name]

    @property
    def current_step_name(self) -> str | None:
        for name, step in self.steps.items():
            if not step.completed:
                return name
        return None
