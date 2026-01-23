# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State

type Repository = ICheckRepository[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    check: Final[Repository]
    machine: Final[IMachine]
    image_saver: Final[ImageSaver | None] = None
    on_done: Final[Callable[[], None]] | None = None

    def start(self) -> Check:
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

        return check

    def move_to_reference(self) -> Check:
        check = self.check.get()
        reference_position = check.start_moving_to_reference()
        self.check.save()

        self.machine.clear_secondary_nozzle_rotation()
        self.machine.move_secondary_nozzle_uncalibrated(reference_position)

        check.finish_moving_to_reference()
        self.check.save()

        return check

    def measure(self) -> Check:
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

        if self.image_saver:
            result = measurement.save_result_image(self.image_saver, result)

        _, position = check.finish_measuring(result)

        self.check.save()

        # move back to the starting position if needed
        self.machine.move_secondary_nozzle_uncalibrated(position)

        return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        check = self.check.get()
        position = check.adjust_position(position)
        self.machine.move_secondary_nozzle_uncalibrated(position)
        self.check.save()
        return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        check = self.check.get()
        check.adjust_options(options=options)
        self.check.save()
        return check

    def confirm_measured(self) -> Check:
        check = self.check.get()
        confirmed_offset = check.confirm_measured()
        self._confirm(confirmed_offset)
        return check

    def confirm_manual(self) -> Check:
        check = self.check.get()
        confirmed_offset = check.confirm_manual()
        self._confirm(confirmed_offset)
        return check

    def _confirm(self, offset: Vec3):
        self.machine.confirm_secondary_nozzle_offset(offset)
        self.check.save()
        self._notify_done()

    def skip(self) -> Check:
        check = self.check.get()
        check.skip()
        self.check.save()
        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()
