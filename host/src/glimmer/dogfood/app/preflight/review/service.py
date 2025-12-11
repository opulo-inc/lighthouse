# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2, Vec3

from .machine_service import IMachineService
from .model import Review, ViewableItem


@dataclass(kw_only=True, slots=True)
class ReviewService(ChangeNotifier):
    review: Final[Review]
    machine: Final[IMachineService]

    def start(self):
        self.review.start()

    @notify_listeners
    def move_to_park(self):
        self.review.stop_viewing_item()
        self.notify_listeners()
        self.machine.move_to_park()

    @notify_listeners
    def _move_head_to_item(self, item: ViewableItem, position: Vec2):
        self.review.start_viewing_item(item, "head")
        self.notify_listeners()
        self.machine.move_head(position)

    @notify_listeners
    def _move_nozzle_to_item(self, nozzle: str, item: ViewableItem, position: Vec3):
        self.review.start_viewing_item(item, ("nozzle", nozzle))
        self.notify_listeners()
        self.machine.move_nozzle(nozzle, position)

    def move_head_to_reference(self):
        self._move_head_to_item("reference", self.machine.reference_position().xy)

    def move_nozzle_to_reference(self, nozzle: str):
        self._move_nozzle_to_item(nozzle, "reference", self.machine.reference_position())

    def move_head_to_feeder(self, feeder_name: str):
        feeder = self.review.job.feeders[feeder_name]

        # This shouldn't happen, but if it does, do the sane thing and park.
        if not feeder.pick_position:
            self.move_to_park()
            return

        self._move_head_to_item(feeder, feeder.pick_position.xy)

    def move_nozzle_to_feeder(self, feeder_name: str):
        feeder = self.review.job.feeders[feeder_name]
        nozzle = feeder.nozzle

        # This shouldn't happen, but if it does, do the sane thing and park.
        if not feeder.pick_position:
            self.move_to_park()
            return

        self._move_nozzle_to_item(nozzle, feeder, feeder.pick_position)

    def move_head_to_fiducial(self, board_name: str, fiducial_name: str):
        fiducial = self.review.job.boards[board_name].fiducials[fiducial_name]
        position = fiducial.confirmed_position or fiducial.pose.world_position

        self._move_head_to_item(fiducial, position)

    def move_nozzle_to_fiducial(self, nozzle: str, board_name: str, fiducial_name: str):
        fiducial = self.review.job.boards[board_name].fiducials[fiducial_name]
        position = fiducial.confirmed_position or fiducial.pose.world_position
        position = Vec3(position, self.machine.workplane_z())

        self._move_nozzle_to_item(nozzle, fiducial, position)

    def move_head_to_placement(self, board_name: str, placement_name: str):
        placement = self.review.job.boards[board_name].placements[placement_name]
        position = placement.pose.world_position

        self._move_head_to_item(placement, position)

    def move_nozzle_to_placement(self, nozzle: str, board_name: str, placement_name: str):
        placement = self.review.job.boards[board_name].placements[placement_name]
        position = placement.pose.world_position
        position = Vec3(position, self.machine.workplane_z() + 0.2)

        self._move_nozzle_to_item(nozzle, placement, position)

    @notify_listeners
    def confirm(self):
        self.review.confirm()
