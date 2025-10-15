# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.dogfood.app.common.jogger import JoggerXYR, TupleXYR

from .base_review import BaseReview
from .types.placement import AlignedPlacement, AlignFailedPlacement, DetectionOptions


@dataclass
class ReviewAlign(BaseReview):
    placement: AlignedPlacement | AlignFailedPlacement

    jogger: JoggerXYR = field(init=False, repr=False)

    did_adjust_detection_options: bool = field(default=False, init=False, repr=False)
    did_adjust_alignment: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        info = self.placement.info
        # TODO: Make provider easier to get to, or pass the robot in?
        robot = self.actions.provider.create_part_alignment_robot(nozzle=info.part.nozzle)
        self.jogger = JoggerXYR(name=f"{info.part.name} pose", robot=robot)

    @property
    def detection_options(self) -> DetectionOptions:
        return self.repository.get_detection_options(self.placement.info.part)

    @override
    def pause_again(self):
        self.pause_points.set_placement_pause_point(
            board_name=self.placement.info.board_name,
            placement_name=self.placement.info.name,
            phase="align",
        )

    def retry_feed_and_pick(self):
        self.actions.clear_feed(self.placement)
        self.resume_and_pause_again()

    def retry_pick(self):
        self.actions.clear_pick(self.placement)
        self.resume_and_pause_again()

    def retry_align(self):
        self.actions.clear_align(self.placement)
        self.resume_and_pause_again()

    def adjust_detection_options(self, options: DetectionOptions):
        self.did_adjust_detection_options = True
        # TODO: Should actually committing this be deferred until operator confirmation?
        self.repository.save_detection_options(
            self.placement.info.part.name,
            options,
        )

    def adjust_alignment(self, xyr: TupleXYR):
        self.did_adjust_alignment = True
        self.jogger.move(xyr)

    def confirm_alignment(self):
        self.did_adjust_alignment = False
        self.placement = self.actions.manual_align(self.placement)

    def cancel_placement(self):
        self.cancel_placement_(self.placement)
