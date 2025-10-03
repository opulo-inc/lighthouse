# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import override

from glimmer.dogfood.app.preflight.types import ConfirmedBoard, FeederSummary
from glimmer.dogfood.framework import action

from .base_step_activity import BaseStepActivity
from .review_preflight import ReviewPreflight


@dataclass(kw_only=True, slots=True, frozen=True)
class State:
    feeders: Mapping[str, FeederSummary]
    boards: Mapping[str, ConfirmedBoard]


@dataclass(kw_only=True)
class ReviewPreflightActivity(BaseStepActivity):
    review_preflight: ReviewPreflight

    @property
    @override
    def state(self) -> State:
        return State(
            feeders={name: FeederSummary.create(feeder) for name, feeder in self.review_preflight.feeders.items()},
            boards=self.review_preflight.boards,
        )

    @action
    def confirm(self):
        self.review_preflight.confirm()
        self.complete_activity()

    @action
    def move_to_park(self):
        return self.review_preflight.move_to_park()

    @action
    def move_nozzle_to_feeder(self, nozzle: str, feeder_name: str):
        return self.review_preflight.move_nozzle_to_feeder(nozzle, feeder_name)

    @action
    def move_head_to_fiducial(self, board_name: str, fiducial_name: str):
        return self.review_preflight.move_head_to_fiducial(board_name, fiducial_name)

    @action
    def move_nozzle_to_fiducial(self, nozzle: str, board_name: str, fiducial_name: str):
        return self.review_preflight.move_nozzle_to_fiducial(nozzle, board_name, fiducial_name)
