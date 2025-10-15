# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity, action

from .review_feed import ReviewFeed
from .types.placement_summary import PlacementSummary


@dataclass(kw_only=True, frozen=True, slots=True)
class State:
    placement: PlacementSummary


@dataclass(kw_only=True)
class ReviewFeedActivity(BaseActivity):
    review: ReviewFeed

    @property
    @override
    def state(self) -> State:
        return State(placement=PlacementSummary.create(self.review.placement))

    @action
    def resume(self):
        self.review.resume()
        self.context.pop_activity()

    @action
    def step_out(self):
        self.review.step_out()
        self.context.pop_activity()

    @action
    def retry_feed(self):
        self.review.retry_feed()
        self.context.pop_activity()

    @action
    def cancel_placement(self):
        self.review.cancel_placement()
        self.context.pop_activity()
