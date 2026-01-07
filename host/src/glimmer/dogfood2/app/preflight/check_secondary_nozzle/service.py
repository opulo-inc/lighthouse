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
from .model import CheckSecondaryNozzle, State
from .values import MeasureNozzleOptions


@dataclass(kw_only=True, slots=True)
class CheckSecondaryNozzleService(ChangeNotifier):
    machine: Final[IMachineService]
    image_publisher: Final[IImagePublisher | None] = None

    check: Final[CheckSecondaryNozzle] = field(default_factory=CheckSecondaryNozzle)

    result_image_url: str | None = field(init=False, default=None)

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @notify_listeners
    def prepare(self):
        machine = self.machine

        name = machine.get_secondary_nozzle_name()
        reference = machine.get_secondary_nozzle_reference_position()
        offset = machine.get_secondary_nozzle_offset()

        self.check.prepare(
            name=name,
            reference_position=reference,
            initial_offset=offset,
        )

    @notify_listeners
    def move_to_reference(self):
        reference_position = self.check.start_moving_to_reference()
        self.notify_listeners()

        self.machine.clear_secondary_nozzle_rotation()
        self.machine.move_secondary_nozzle_uncalibrated(reference_position)

        self.check.finish_moving_to_reference()

    @notify_listeners
    def measure(self):
        check = self.check
        machine = self.machine

        if check.state == State.PREPARED:
            self.move_to_reference()

        position = check.start_measuring()
        self.notify_listeners()

        result = machine.measure_secondary_nozzle_position(
            starting_position=position,
            options=check.options,
        )

        _, position, image = check.finish_measuring(result)

        # move back to the starting position if needed
        self.machine.move_secondary_nozzle_uncalibrated(position)

        if self.image_publisher:
            self.result_image_url = self.image_publisher.publish_image(image)

    @notify_listeners
    def adjust_position(self, position: Vec2 | Vec3):
        position = self.check.adjust_position(position)
        self.machine.move_secondary_nozzle_uncalibrated(position)

    @notify_listeners
    def adjust_options(self, options: MeasureNozzleOptions):
        self.check.adjust_options(options=options)

    @notify_listeners
    def confirm_measured(self):
        confirmed_offset = self.check.confirm_measured()
        self._confirm(confirmed_offset)

    @notify_listeners
    def confirm_manual(self):
        confirmed_offset = self.check.confirm_manual()
        self._confirm(confirmed_offset)

    def _confirm(self, offset: Vec3):
        self.machine.confirm_secondary_nozzle_offset(offset)

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()
