# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Event
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common import store as storepkg

from .machine import IMachine
from .model import Check, State


class IDatastore(Protocol):
    class RO(Protocol):
        check: Final[storepkg.singleton.IReader[Check]]
        calibration: Final[calpkg.IReader]

    class RW(Protocol):
        check: Final[storepkg.singleton.IWriter[Check]]
        calibration: Final[calpkg.IWriter]
        images: Final[managed_images.IWriter]

    @contextmanager
    def ro(self) -> Generator[RO]: ...

    @contextmanager
    def rw(self) -> Generator[RW]: ...


@dataclass(kw_only=True, slots=True, frozen=True)
class SavedEvent:
    check: Check


@dataclass(kw_only=True, slots=True, repr=False)
class Service:
    datastore: Final[IDatastore]
    machine: Final[IMachine]
    on_saved: Final[Event[SavedEvent]] = field(default_factory=Event)
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        with self.datastore.ro() as ds:
            return ds.check.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, IDatastore.RW, Callable[[], None]]]:
        with self.datastore.rw() as ds:
            check = ds.check.get()

            def notify():
                ds.check.save(check)
                self.on_saved.emit(SavedEvent(check=check))

            yield check, ds, notify

            notify()

    def start(self) -> Check:
        with self._mut() as (check, ds, _):
            calibration = ds.calibration.get()
            # TODO: Better
            assert calibration is not None

            rough_position = calibration.nominal_visual_home_position
            was_previously_homed = self.machine.is_visually_homed()

            check.start(
                rough_position=rough_position,
                was_previously_homed=was_previously_homed,
            )

            return check

    def move_to_initial(self) -> Check:
        with self._mut() as (check, _, notify):
            initial_position = check.start_moving_to_initial()
            notify()

            self.machine.move_head_uncalibrated(initial_position)

            check.finish_moving_to_initial()
            return check

    def measure(self) -> Check:
        with self._mut() as (check, ds, notify):
            if check.state == State.STARTED:
                self.move_to_initial()

            position = check.start_measuring()
            notify()

            result = self.machine.measure_visual_home_position(
                starting_position=position,
                options=check.options,
            )

            result = measurement.save_result_image(
                ds.images,
                result,
            )

            _, position = check.finish_measuring(result)
            notify()

            # move back to the starting position if needed
            self.machine.move_head_uncalibrated(position)

            return check

    def adjust_position(self, position: Vec2) -> Check:
        with self._mut() as (check, _, notify):
            check.adjust_position(position)
            notify()

            self.machine.move_head_uncalibrated(position)

            return check

    def adjust_options(self, options: measurement.FiducialOptions) -> Check:
        with self._mut() as (check, _, _):
            check.adjust_options(options=options)
            return check

    def confirm_measured(self) -> Check:
        with self._mut() as (check, _, _):
            confirmed_position = check.confirm_measured()

        self.machine.confirm_visual_home_position(confirmed_position)
        self._notify_done()

        return check

    def confirm_manual(self) -> Check:
        with self._mut() as (check, _, _):
            confirmed_position = check.confirm_manual()

        self.machine.confirm_visual_home_position(confirmed_position)
        self._notify_done()

        return check

    def skip(self) -> Check:
        with self._mut() as (check, _, _):
            check.skip()

        self._notify_done()

        return check

    def _notify_done(self):
        if self.on_done:
            self.on_done()
