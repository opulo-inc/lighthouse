# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app import image_publisher
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State

type Repository = ICheckRepository[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    machine: Final[IMachine]
    image_publisher: Final[image_publisher.Service | None] = None
    on_done: Final[Callable[[], None]] | None = None

    def start(self):
        check = self.check.get()
        machine = self.machine

        name = machine.get_secondary_nozzle_name()
        reference = machine.get_secondary_nozzle_reference_position()
        offset = machine.get_secondary_nozzle_offset()

        check.start(
            name=name,
            reference_position=reference,
            initial_offset=offset,
        )

    def move_to_reference(self):
        check = self.check.get()
        reference_position = check.start_moving_to_reference()
        self.check.save()

        self.machine.clear_secondary_nozzle_rotation()
        self.machine.move_secondary_nozzle_uncalibrated(reference_position)

        check.finish_moving_to_reference()
        self.check.save()

    def measure(self):
        check = self.check.get()
        machine = self.machine

        if check.state == State.STARTED:
            self.move_to_reference()

        position = check.start_measuring()
        self.check.save()

        result = machine.measure_secondary_nozzle_position(
            starting_position=position,
            options=check.options,
        )

        _, position, image = check.finish_measuring(result)

        if self.image_publisher:
            check.result_image_url = self.image_publisher.publish_image(image)

        self.check.save()

        # move back to the starting position if needed
        self.machine.move_secondary_nozzle_uncalibrated(position)

    def adjust_position(self, position: Vec2 | Vec3):
        check = self.check.get()
        position = check.adjust_position(position)
        self.machine.move_secondary_nozzle_uncalibrated(position)
        self.check.save()

    def adjust_options(self, options: measurement.NozzleOptions):
        check = self.check.get()
        check.adjust_options(options=options)
        self.check.save()

    def confirm_measured(self):
        check = self.check.get()
        confirmed_offset = check.confirm_measured()
        self._confirm(confirmed_offset)
        return check

    def confirm_manual(self):
        check = self.check.get()
        confirmed_offset = check.confirm_manual()
        self._confirm(confirmed_offset)
        return check

    def _confirm(self, offset: Vec3):
        self.machine.confirm_secondary_nozzle_offset(offset)
        self.check.save()
        self._notify_done()

    def skip(self):
        check = self.check.get()
        check.skip()
        self.check.save()
        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()
