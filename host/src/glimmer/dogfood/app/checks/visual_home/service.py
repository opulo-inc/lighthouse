# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import measurement

from .machine import IMachine
from .model import Check, State


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True, repr=False)
class Service:
    settings: Final[settingspkg.Service]
    machine: Final[IMachine]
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
            settings = self.settings.simplified()

            rough_position = settings.nominal_homing_fiducial_position
            was_previously_homed = self.machine.is_visually_homed()

            check.start(
                rough_position=rough_position,
                was_previously_homed=was_previously_homed,
            )

            return check

    def move_to_initial(self) -> Check:
        with self._mut() as check:
            initial_position = check.start_moving_to_initial()
            self._notify()

            self.machine.move_head_uncalibrated(initial_position)

            check.finish_moving_to_initial()
            return check

    def measure(self) -> Check:
        with self._mut() as check:
            if check.state == State.STARTED:
                self.move_to_initial()

            position = check.start_measuring()
            self._notify()

            result = self.machine.measure_visual_home_position(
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
            self.machine.move_head_uncalibrated(position)

            return check

    def adjust_position(self, position: Vec2) -> Check:
        with self._mut() as check:
            check.adjust_position(position)
            self._notify()

            self.machine.move_head_uncalibrated(position)

            return check

    def adjust_options(self, options: measurement.FiducialOptions) -> Check:
        with self._mut() as check:
            check.adjust_options(options=options)
            return check

    def confirm_measured(self) -> Check:
        with self._mut() as check:
            confirmed_position = check.confirm_measured()

        self.machine.confirm_visual_home_position(confirmed_position)
        self.on_done.emit(check)

        return check

    def confirm_manual(self) -> Check:
        with self._mut() as check:
            confirmed_position = check.confirm_manual()

        self.machine.confirm_visual_home_position(confirmed_position)
        self.on_done.emit(check)

        return check

    def skip(self) -> Check:
        with self._mut() as check:
            check.skip()

        self.on_done.emit(check)

        return check
