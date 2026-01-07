# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood2.app.common.image_publisher import IImagePublisher

from .machine_service import IMachineService
from .model import CheckBottomCamera, State
from .values import MeasureNozzleOptions


@dataclass(kw_only=True, slots=True)
class CheckBottomCameraService(ChangeNotifier):
    machine: Final[IMachineService]
    image_publisher: Final[IImagePublisher | None] = None
    check: Final[CheckBottomCamera] = field(default_factory=CheckBottomCamera)

    position_result_image_url: str | None = field(init=False, default=None)
    pixels_per_mm_result_image_url: str | None = field(init=False, default=None)

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @notify_listeners
    def prepare(self):
        machine = self.machine

        position = machine.get_bottom_camera_position()
        pixels_per_mm = machine.get_bottom_camera_pixels_per_mm()

        self.check.prepare(
            position=position,
            pixels_per_mm=pixels_per_mm,
        )

    @notify_listeners
    def move_to_start(self):
        start_position = self.check.start_moving_to_start()
        self.notify_listeners()

        self.machine.move_bottom_camera_nozzle(start_position)

        self.check.finish_moving_to_start()

    @notify_listeners
    def measure_position(self):
        check = self.check
        machine = self.machine

        if check.state == State.PREPARED:
            self.move_to_start()

        start_position = check.start_measuring_position()
        self.notify_listeners()

        result = machine.measure_bottom_camera_position(
            starting_position=start_position.xy,
            options=check.options,
        )

        _, position, image = check.finish_measuring_position(result)

        self.machine.move_bottom_camera_nozzle(position)

        if self.image_publisher:
            self.position_result_image_url = self.image_publisher.publish_image(image)

    @notify_listeners
    def adjust_position(self, position: Vec2 | Vec3):
        position = self.check.adjust_position(position)
        self.machine.move_bottom_camera_nozzle(position)

    @notify_listeners
    def adjust_options(self, options: MeasureNozzleOptions):
        self.check.adjust_options(options=options)

    @notify_listeners
    def confirm_measured_position(self):
        confirmed_position = self.check.confirm_measured_position()
        self.machine.confirm_bottom_camera_position(confirmed_position)

    @notify_listeners
    def confirm_manual_position(self):
        confirmed_position = self.check.confirm_manual_position()
        self.machine.confirm_bottom_camera_position(confirmed_position)

    @notify_listeners
    def measure_pixels_per_mm(self):
        check = self.check
        machine = self.machine

        check.start_measuring_pixels_per_mm()
        self.notify_listeners()

        result = machine.measure_bottom_camera_pixels_per_mm(
            starting_position=check.position.xy,
            options=check.options,
        )

        _, image = check.finish_measuring_pixels_per_mm(result)

        # Move back to the central position after measuring.
        self.machine.move_bottom_camera_nozzle(check.position)

        if self.image_publisher:
            self.pixels_per_mm_result_image_url = self.image_publisher.publish_image(image)

    @notify_listeners
    def confirm_measured_pixels_per_mm(self):
        pixels_per_mm = self.check.confirm_measured_pixels_per_mm()
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

    @notify_listeners
    def confirm_manual_pixels_per_mm(self):
        pixels_per_mm = self.check.confirm_manual_pixels_per_mm()
        self.machine.confirm_bottom_camera_pixels_per_mm(pixels_per_mm)

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()
