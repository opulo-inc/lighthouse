# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Angle, Vec2, Vec2Like
from glimmer.dogfood.app.common.jogger.jogger import JoggerXYR
from glimmer.dogfood.framework import BaseActivity, action

from .review_align import ReviewAlign
from .types.placement import DetectionOptions
from .types.placement_summary import PlacementSummary


@dataclass(kw_only=True, frozen=True, slots=True)
class State:
    placement: PlacementSummary
    detection_options: DetectionOptions
    jogger: JoggerXYR.Summary
    did_adjust_detection_options: bool
    did_adjust_alignment: bool


@dataclass(kw_only=True)
class ReviewAlignActivity(BaseActivity):
    review: ReviewAlign

    @property
    @override
    def state(self) -> State:
        return State(
            placement=PlacementSummary.create(self.review.placement),
            detection_options=self.review.detection_options,
            jogger=self.review.jogger.summary,
            did_adjust_detection_options=self.review.did_adjust_detection_options,
            did_adjust_alignment=self.review.did_adjust_alignment,
        )

    @action
    def resume(self):
        self.review.resume()
        self.context.pop_activity()

    @action
    def step_out(self):
        self.review.step_out()
        self.context.pop_activity()

    @action
    def retry_feed_and_pick(self):
        self.review.retry_feed_and_pick()
        self.context.pop_activity()

    @action
    def retry_pick(self):
        self.review.retry_pick()
        self.context.pop_activity()

    @action
    def retry_align(self):
        self.review.retry_align()
        self.context.pop_activity()

    @action
    def adjust_detection_options(self, options: DetectionOptions):
        self.review.adjust_detection_options(options)

    @action
    def adjust_alignment(self, xyr: tuple[Vec2Like, float]):
        xy, r = xyr
        self.review.adjust_alignment((Vec2(xy), Angle(degrees=r)))

    @action
    def confirm_alignment(self):
        self.review.confirm_alignment()

    @action
    def cancel_placement(self):
        self.review.cancel_placement()
        self.context.pop_activity()
