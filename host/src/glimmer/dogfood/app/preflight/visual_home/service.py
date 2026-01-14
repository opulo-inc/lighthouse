# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.dogfood.app import image_publisher
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State

type Repository = ICheckRepository[Check]


@dataclass(kw_only=True, slots=True, repr=False)
class Service:
    check: Final[Repository]
    machine: Final[IMachine]
    image_publisher: Final[image_publisher.IService | None] = None
    on_done: Final[Callable[[], None]] | None = None

    def start(self):
        check = self.check.get()

        rough_position = self.machine.get_visual_home_position()
        was_previously_homed = self.machine.is_visually_homed()

        check.start(
            rough_position=rough_position,
            was_previously_homed=was_previously_homed,
        )

        self.check.save()

    def move_to_initial(self):
        check = self.check.get()

        initial_position = check.start_moving_to_initial()
        self.check.save()

        self.machine.move_head_uncalibrated(initial_position)

        check.finish_moving_to_initial()
        self.check.save()

    def measure(self):
        check = self.check.get()
        machine = self.machine

        if check.state == State.STARTED:
            self.move_to_initial()

        position = check.start_measuring()
        self.check.save()

        result = machine.measure_visual_home_position(
            starting_position=position,
            options=check.options,
        )

        _, position, image = check.finish_measuring(result)

        if self.image_publisher:
            check.result_image_url = self.image_publisher.publish_image(image)

        self.check.save()

        # move back to the starting position if needed
        self.machine.move_head_uncalibrated(position)

    def adjust_position(self, position: Vec2):
        check = self.check.get()
        check.adjust_position(position)
        self.machine.move_head_uncalibrated(position)
        self.check.save()

    def adjust_options(self, options: measurement.FiducialOptions):
        check = self.check.get()
        check.adjust_options(options=options)
        self.check.save()

    def confirm_measured(self):
        check = self.check.get()
        confirmed_position = check.confirm_measured()

        self.machine.confirm_visual_home_position(confirmed_position)
        self.check.save()
        self._notify_done()
        return check

    def confirm_manual(self):
        check = self.check.get()
        confirmed_position = check.confirm_manual()

        self.machine.confirm_visual_home_position(confirmed_position)
        self.check.save()
        self._notify_done()
        return check

    def skip(self):
        check = self.check.get()
        check.skip()
        self.check.save()
        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done:
            self.on_done()
