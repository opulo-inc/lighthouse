# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Event
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.common import store as storepkg

from .machine import IMachine
from .model import Check


class IDatastore(Protocol):
    class RO(Protocol):
        check: Final[storepkg.singleton.IReader[Check]]
        calibration: Final[calpkg.IReader]

    class RW(Protocol):
        check: Final[storepkg.singleton.IWriter[Check]]
        calibration: Final[calpkg.IWriter]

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
        machine = self.machine

        with self._mut() as (check, ds, _):
            calibration = ds.calibration.get()
            # TODO: Better?
            assert calibration is not None, "Calibration data must be available"

            name = machine.get_primary_nozzle_name()
            reference = calibration.primary_nozzle_reference_position
            offset = calibration.primary_nozzle_offset

            check.start(
                name=name,
                reference_position=reference,
                initial_offset=offset,
            )

            return check

    def move_to_reference(self) -> Check:
        with self._mut() as (check, _, notify):
            position = check.start_moving_to_reference()
            notify()

            self.machine.clear_primary_nozzle_rotation()
            self.machine.move_primary_nozzle_uncalibrated(position)

            check.finish_moving_to_reference()
            return check

    def adjust_position(self, position: Vec3) -> Check:
        with self._mut() as (check, _, notify):
            check.adjust_position(position)
            notify()

            self.machine.move_primary_nozzle_uncalibrated(position)

            return check

    def confirm(self) -> Check:
        with self._mut() as (check, ds, _):
            cal = ds.calibration.get()
            # TODO: Better?
            assert cal is not None, "Calibration data must be available"

            cal.primary_nozzle_offset = check.offset
            ds.calibration.save(cal)
            self.machine.confirm_primary_nozzle_offset(check.offset)

            check.confirm()

        if self.on_done:
            self.on_done()

        return check

    def skip(self) -> Check:
        with self._mut() as (check, _, _):
            check.skip()

        if self.on_done:
            self.on_done()

        return check
