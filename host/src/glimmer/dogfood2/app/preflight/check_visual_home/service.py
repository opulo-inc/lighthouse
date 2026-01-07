# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2
from glimmer.dogfood2.app.common.image_publisher import IImagePublisher

from .machine_service import IMachineService
from .model import CheckVisualHome, State
from .values import MeasureFiducialOptions


@dataclass(kw_only=True, slots=True)
class CheckVisualHomeService(ChangeNotifier):
    machine: Final[IMachineService]
    image_publisher: Final[IImagePublisher | None] = None

    check: Final[CheckVisualHome] = field(default_factory=CheckVisualHome)

    result_image_url: str | None = field(init=False, default=None)

    @notify_listeners
    def prepare(self):
        rough_position = self.machine.get_visual_home_position()
        was_previously_homed = self.machine.is_visually_homed()
        self.check.prepare(
            rough_position=rough_position,
            was_previously_homed=was_previously_homed,
        )

    @notify_listeners
    def move_to_start(self):
        initial_position = self.check.start_moving_to_start()
        self.notify_listeners()

        self.machine.move_head_uncalibrated(initial_position)

        self.check.finish_moving_to_start()

    @notify_listeners
    def measure(self):
        check = self.check
        machine = self.machine

        if check.state == State.PREPARED:
            self.move_to_start()

        position = check.start_measuring()
        self.notify_listeners()

        result = machine.measure_visual_home_position(
            starting_position=position,
            options=check.options,
        )

        _, position, image = check.finish_measuring(result)

        # move back to the starting position if needed
        self.machine.move_head_uncalibrated(position)

        if self.image_publisher:
            self.result_image_url = self.image_publisher.publish_image(image)

    @notify_listeners
    def adjust_position(self, position: Vec2):
        self.check.adjust_position(position)
        self.machine.move_head_uncalibrated(position)

    @notify_listeners
    def adjust_options(self, options: MeasureFiducialOptions):
        self.check.adjust_options(options=options)

    @notify_listeners
    def confirm_measured(self):
        confirmed_position = self.check.confirm_measured()
        self.machine.confirm_visual_home_position(confirmed_position)

    @notify_listeners
    def confirm_manual(self):
        confirmed_position = self.check.confirm_manual()
        self.machine.confirm_visual_home_position(confirmed_position)

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()
