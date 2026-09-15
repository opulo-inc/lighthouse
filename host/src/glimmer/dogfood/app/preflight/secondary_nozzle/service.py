# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Event
from glimmer.common.geometry import Vec2, Vec3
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


@dataclass(kw_only=True, slots=True)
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
            cal = ds.calibration.get()
            assert cal is not None

            machine = self.machine

            name = machine.get_secondary_nozzle_name()
            reference = cal.bottom_camera_position
            offset = cal.secondary_nozzle_offset

            check.start(
                name=name,
                reference_position=reference,
                initial_offset=offset,
            )

            return check

    def move_to_reference(self) -> Check:
        with self._mut() as (check, _, notify):
            reference_position = check.start_moving_to_reference()
            notify()

            self.machine.clear_secondary_nozzle_rotation()
            self.machine.move_secondary_nozzle_uncalibrated(reference_position)

            check.finish_moving_to_reference()

            return check

    def measure(self) -> Check:
        with self._mut() as (check, ds, notify):
            if check.state == State.STARTED:
                self.move_to_reference()

            position = check.start_measuring()
            notify()

            result = self.machine.measure_secondary_nozzle_position(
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
            self.machine.move_secondary_nozzle_uncalibrated(position)

        return check

    def adjust_position(self, position: Vec2 | Vec3) -> Check:
        with self._mut() as (check, _, notify):
            position = check.adjust_position(position)
            notify()

            self.machine.move_secondary_nozzle_uncalibrated(position)

            return check

    def adjust_options(self, options: measurement.NozzleOptions) -> Check:
        with self._mut() as (check, _, _):
            check.adjust_options(options=options)
            return check

    def confirm_measured(self) -> Check:
        with self._mut() as (check, _, _):
            confirmed_offset = check.confirm_measured()
            self._save_offset(confirmed_offset)

        self._notify_done()
        return check

    def confirm_manual(self) -> Check:
        with self._mut() as (check, _, _):
            confirmed_offset = check.confirm_manual()
            self._save_offset(confirmed_offset)

        self._notify_done()
        return check

    def _save_offset(self, confirmed_offset: Vec3):
        with self.datastore.rw() as ds:
            cal = ds.calibration.get()
            assert cal is not None
            cal.secondary_nozzle_offset = confirmed_offset
            ds.calibration.save(cal)

        self.machine.confirm_secondary_nozzle_offset(confirmed_offset)

    def skip(self) -> Check:
        with self._mut() as (check, _, _):
            check.skip()

        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done is not None:
            self.on_done()
