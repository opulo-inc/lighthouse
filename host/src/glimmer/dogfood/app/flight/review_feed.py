# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from .base_review import BaseReview
from .types.placement import FedPlacement, FeedFailedPlacement


@dataclass(kw_only=True)
class ReviewFeed(BaseReview):
    placement: FedPlacement | FeedFailedPlacement

    @override
    def pause_again(self):
        self.pause_points.set_placement_pause_point(
            board_name=self.placement.info.board_name,
            placement_name=self.placement.info.name,
            phase="feed",
        )

    def retry_feed(self):
        self.actions.clear_feed(self.placement)
        self.resume_and_pause_again()

    def cancel_placement(self):
        self.cancel_placement_(self.placement)

    # TODO: Jog feeder? Try another feeder?
