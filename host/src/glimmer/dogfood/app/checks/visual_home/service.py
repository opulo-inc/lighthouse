# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import measurement
from glimmer.dogfood.common import store

from .machine import IMachine
from .model import Check, State

type IStore = store.singleton.IStore[Check]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True, repr=False)
class Service:
    store: Final[IStore]
    settings: Final[settingspkg.Service]
    machine: Final[IMachine]
    images: Final[managed_images.IWriter]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    def get(self) -> Check:
        return self.store.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, Callable[[], None]]]:
        check = self.get()

        def notify():
            self.store.save(check)
            self.on_changed.emit(check)

        yield check, notify

        notify()

    def start(self) -> Check:
        with self._mut() as (check, _):
            settings = self.settings.simplified()

            rough_position = settings.nominal_homing_fiducial_position
            was_previously_homed = self.machine.is_visually_homed()

            check.start(
                rough_position=rough_position,
                was_previously_homed=was_previously_homed,
            )

            return check

    def move_to_initial(self) -> Check:
        with self._mut() as (check, notify):
            initial_position = check.start_moving_to_initial()
            notify()

            self.machine.move_head_uncalibrated(initial_position)

            check.finish_moving_to_initial()
            return check

    def measure(self) -> Check:
        with self._mut() as (check, notify):
            if check.state == State.STARTED:
                self.move_to_initial()

            position = check.start_measuring()
            notify()

            result = self.machine.measure_visual_home_position(
                starting_position=position,
                options=check.options,
            )

            result = measurement.save_result_image(
                self.images,
                result,
            )

            _, position = check.finish_measuring(result)
            notify()

            # move back to the starting position if needed
            self.machine.move_head_uncalibrated(position)

            return check

    def adjust_position(self, position: Vec2) -> Check:
        with self._mut() as (check, notify):
            check.adjust_position(position)
            notify()

            self.machine.move_head_uncalibrated(position)

            return check

    def adjust_options(self, options: measurement.FiducialOptions) -> Check:
        with self._mut() as (check, _):
            check.adjust_options(options=options)
            return check

    def confirm_measured(self) -> Check:
        with self._mut() as (check, _):
            confirmed_position = check.confirm_measured()

        self.machine.confirm_visual_home_position(confirmed_position)
        self.on_done.emit(check)

        return check

    def confirm_manual(self) -> Check:
        with self._mut() as (check, _):
            confirmed_position = check.confirm_manual()

        self.machine.confirm_visual_home_position(confirmed_position)
        self.on_done.emit(check)

        return check

    def skip(self) -> Check:
        with self._mut() as (check, _):
            check.skip()

        self.on_done.emit(check)

        return check
