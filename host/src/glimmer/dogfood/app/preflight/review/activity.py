# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import ReviewService


@dataclass(kw_only=True)
class ReviewActivity(BaseActivity):
    service: ReviewService

    @property
    @override
    def state(self) -> s.Review:
        return s.Review.from_model(self.service.review)

    def __post_init__(self):
        self.service.add_listener(self.notify_listeners)

    @override
    def on_start(self):
        self.service.start()

    @action
    def move_to_park(self):
        self.service.move_to_park()

    @action
    def move_head_to_reference(self):
        self.service.move_head_to_reference()

    @action
    def move_nozzle_to_reference(self, nozzle: str):
        self.service.move_nozzle_to_reference(nozzle)

    @action
    def move_head_to_feeder(self, feeder: str):
        self.service.move_head_to_feeder(feeder)

    @action
    def move_nozzle_to_feeder(self, feeder: str):
        self.service.move_nozzle_to_feeder(feeder)

    @action
    def move_head_to_fiducial(self, board_name: str, fiducial_name: str):
        self.service.move_head_to_fiducial(board_name, fiducial_name)

    @action
    def move_nozzle_to_fiducial(self, nozzle: str, board_name: str, fiducial_name: str):
        self.service.move_nozzle_to_fiducial(nozzle, board_name, fiducial_name)

    @action
    def move_head_to_placement(self, board_name: str, placement_name: str):
        self.service.move_head_to_placement(board_name, placement_name)

    @action
    def move_nozzle_to_placement(self, nozzle: str, board_name: str, placement_name: str):
        self.service.move_nozzle_to_placement(nozzle, board_name, placement_name)

    @action
    def confirm(self):
        self.service.confirm()
        self.context.pop_activity()
