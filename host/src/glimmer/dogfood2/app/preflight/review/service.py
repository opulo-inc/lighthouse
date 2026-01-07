# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec3
from glimmer.dogfood2.app.job import Feeder, Fiducial, Job, Placement

from .machine_service import IMachineService
from .model import ItemView, Review, ViewableItem, ViewableItemKey
from .values import CalibrationInfo


@dataclass(kw_only=True, slots=True)
class ReviewService(ChangeNotifier):
    review: Final[Review]
    machine: Final[IMachineService]

    def __post_init__(self):
        self.review.add_listener(self.notify_listeners)

    @classmethod
    def create(cls, job: Job, *, machine: IMachineService):
        return cls(
            review=Review(job=job),
            machine=machine,
        )

    @property
    def calibration_info(self) -> CalibrationInfo:
        return CalibrationInfo(
            visual_home_position=self.machine.get_visual_home_position(),
            bottom_camera_position=self.machine.get_bottom_camera_position(),
            bottom_camera_pixels_per_mm=self.machine.get_bottom_camera_pixels_per_mm(),
            primary_nozzle_offset=self.machine.get_primary_nozzle_offset(),
            secondary_nozzle_offset=self.machine.get_secondary_nozzle_offset(),
            workplane_z=self.machine.get_workplane_z(),
        )

    def start(self):
        self.review.start(calibration_info=self.calibration_info)

    @notify_listeners
    def move_to_park(self):
        self.review.stop_viewing_item()
        self.notify_listeners()
        self.machine.move_to_park()

    @notify_listeners
    def view_item(self, item: ViewableItem | ViewableItemKey, view: ItemView):
        item, view = self.review.start_viewing_item(item, view)
        self.notify_listeners()

        position = self.get_item_position(item)

        if position is None:
            self.move_to_park()
            return

        self.move_to_view(view, position)

    def get_item_position(self, item: ViewableItem) -> Vec3 | None:
        cal_info = self.calibration_info

        match item:
            case "visual_home":
                return Vec3(cal_info.visual_home_position, cal_info.workplane_z)
            case "bottom_camera":
                return cal_info.bottom_camera_position
            case Feeder() as feeder:
                return feeder.pick_position
            case Fiducial() as fiducial:
                xy = fiducial.confirmed_position or fiducial.pose.world_position
                z = cal_info.workplane_z
                return Vec3(xy, z)
            case Placement() as placement:
                xy = placement.pose.world_position
                z = cal_info.workplane_z + 0.2
                return Vec3(xy, z)

    def move_to_view(self, view: ItemView, position: Vec3):
        match view:
            case "head":
                self.machine.move_head(position.xy)
            case ["nozzle", nozzle]:
                self.machine.move_nozzle(nozzle, position)

    @notify_listeners
    def confirm(self):
        if self.review.is_viewing_item:
            self.move_to_park()
        self.review.confirm()

    def cancel(self):
        self.review.cancel()
