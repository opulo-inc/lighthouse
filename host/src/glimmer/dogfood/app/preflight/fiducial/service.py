# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.dogfood.app import image_publisher
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    check: ICheckRepository[Check]
    machine: Final[IMachine]
    image_publisher: Final[image_publisher.Service | None] = None

    def start(self):
        pass

    def move_to_start(self):
        check = self.check.get()
        start_position = check.start_moving_to_start()
        self.check.save()

        self.machine.move_head(start_position)

        check.finish_moving_to_start()
        self.check.save()

    def measure(self):
        check = self.check.get()
        machine = self.machine

        if check.state == State.INITIAL:
            self.move_to_start()

        position = check.start_measuring()
        self.check.save()

        result = machine.measure_fiducial_position(
            starting_position=position,
            options=check.options,
        )

        _, position, image = check.finish_measuring(result)

        if self.image_publisher:
            check.result_image_url = self.image_publisher.publish_image(image)

        self.check.save()

        # move back to starting position if needed
        self.machine.move_head(position)

    def adjust_position(self, position: Vec2):
        check = self.check.get()
        position = check.adjust_position(position)
        self.check.save()
        self.machine.move_head(position)

    def adjust_options(self, options: measurement.FiducialOptions):
        check = self.check.get()
        check.adjust_options(options=options)
        self.check.save()

    def confirm_measured(self):
        check = self.check.get()
        check.confirm_measured()
        self.check.save()
        return check

    def confirm_manual(self):
        check = self.check.get()
        check.confirm_manual()
        self.check.save()
        return check

    def skip(self):
        check = self.check.get()
        check.skip()
        self.check.save()
        return check
