# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    check: ICheckRepository[Check]
    machine: Final[IMachine]
    image_saver: Final[ImageSaver | None] = None

    def start(self) -> Check:
        check = self.check.get()
        return check

    def move_to_start(self) -> Check:
        check = self.check.get()
        start_position = check.start_moving_to_start()
        self.check.save()

        self.machine.move_head(start_position)

        check.finish_moving_to_start()
        self.check.save()

        return check

    def measure(self) -> Check:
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

        if self.image_saver:
            result = measurement.save_result_image(self.image_saver, result)

        _, position = check.finish_measuring(result)

        self.check.save()

        # move back to starting position if needed
        self.machine.move_head(position)

        return check

    def adjust_position(self, position: Vec2) -> Check:
        check = self.check.get()
        position = check.adjust_position(position)
        self.check.save()
        self.machine.move_head(position)
        return check

    def adjust_options(self, options: measurement.FiducialOptions) -> Check:
        check = self.check.get()
        check.adjust_options(options=options)
        self.check.save()
        return check

    def confirm_measured(self) -> Check:
        check = self.check.get()
        check.confirm_measured()
        self.check.save()
        return check

    def confirm_manual(self) -> Check:
        check = self.check.get()
        check.confirm_manual()
        self.check.save()
        return check

    def skip(self):
        check = self.check.get()
        check.skip()
        self.check.save()
        return check
