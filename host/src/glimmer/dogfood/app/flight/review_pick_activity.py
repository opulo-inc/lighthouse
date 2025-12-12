# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3, Vec3Like
from glimmer.dogfood.app.common.jogger.jogger import JoggerXYZ
from glimmer.dogfood.framework import BaseActivity, action

from .review_pick import ReviewPick
from .types.placement_summary import PlacementSummary


@dataclass(kw_only=True, frozen=True, slots=True)
class State:
    placement: PlacementSummary
    jogger: JoggerXYZ.Summary
    is_vacuum_enabled: bool
    did_adjust_position: bool
    did_discard: bool


@dataclass(kw_only=True)
class ReviewPickActivity(BaseActivity):
    review: ReviewPick

    @property
    @override
    def state(self) -> State:
        return State(
            placement=PlacementSummary.create(self.review.placement),
            jogger=self.review.jogger.summary,
            is_vacuum_enabled=self.review.robot.is_vacuum_enabled,
            did_adjust_position=self.review.did_adjust_position,
            did_discard=self.review.did_discard,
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
    def discard(self):
        self.review.discard()

    @action
    def move_to_pick_position(self):
        self.review.move_to_pick_position()

    @action
    def set_vacuum_enabled(self, *, enabled: bool):
        self.review.set_vacuum_enabled(enabled=enabled)

    @action
    def adjust_position(self, xyz: Vec3Like):
        self.review.adjust_position(Vec3(xyz))

    @action
    def confirm_pick(self):
        self.review.confirm_pick()

    @action
    def cancel_placement(self):
        self.review.cancel_placement()
        self.context.pop_activity()
