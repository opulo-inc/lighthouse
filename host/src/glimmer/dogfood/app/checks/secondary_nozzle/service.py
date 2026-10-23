# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import measurement

from .machine import IMachine
from .model import Check, State


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    settings: Final[settingspkg.Service]
    images: Final[managed_images.IWriter]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)
    _check: Check = field(default_factory=Check, init=False)

    def get(self) -> Check:
        return self._check

    @contextmanager
    def _mut(self) -> Generator[Check]:
        yield self._check
        self._notify()

    def _notify(self):
        self.on_changed.emit(self._check)

    def reset(self):
        self._check = Check()
        self._notify()

    def start(self) -> Check:
        with self._mut() as check:
            machine = self.machine
            settings = self.settings.simplified()

            name = machine.get_secondary_nozzle_name()
            reference = Vec3(settings.bottom_camera_position, settings.bottom_camera_focal_z)
            offset = Vec3(settings.right_nozzle_offset, 0)

            check.start(
                name=name,
                reference_position=reference,
                initial_offset=offset,
            )

            return check

    def move_to_reference(self) -> Check:
        with self._mut() as check:
            reference_position = check.start_moving_to_reference()
            self._notify()

            self.machine.clear_secondary_nozzle_rotation()
            self.machine.move_secondary_nozzle_uncalibrated(reference_position)

            check.finish_moving_to_reference()

            return check

    def measure(self) -> Check:
        with self._mut() as check:
            if check.state == State.STARTED:
                self.move_to_reference()

            position = check.start_measuring()
            self._notify()

            result = self.machine.measure_secondary_nozzle_position(
                starting_position=position,
                options=check.options,
            )

            result = measurement.save_result_image(
                self.images,
                result,
            )

            _, position = check.finish_measuring(result)
            self._notify()

            # move back to the starting position if needed
            self.machine.move_secondary_nozzle_uncalibrated(position)

        return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self._mut() as check:
            position = check.adjust_position(position)
            self._notify()

            self.machine.move_secondary_nozzle_uncalibrated(position)

            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self._mut() as check:
            check.adjust_options(options=options)
            return check

    def confirm_measured(self) -> Check:
        with self._mut() as check:
            confirmed_offset = check.confirm_measured()
            self._save_offset(confirmed_offset)

        self.on_done.emit(check)
        return check

    def confirm_manual(self) -> Check:
        with self._mut() as check:
            confirmed_offset = check.confirm_manual()
            self._save_offset(confirmed_offset)

        self.on_done.emit(check)
        return check

    def _save_offset(self, confirmed_offset: Vec3):
        self.machine.confirm_secondary_nozzle_offset(confirmed_offset)

        settings = self.settings.simplified()
        settings.left_nozzle_offset = confirmed_offset.xy
        self.settings.save(settings)

    def skip(self) -> Check:
        with self._mut() as check:
            check.skip()

        self.on_done.emit(check)
        return check
