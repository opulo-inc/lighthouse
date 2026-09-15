# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.common import store as storepkg

from .machine import IMachine
from .model import Check, ViewableItemAndView, ViewableItemKey


class RO(Protocol):
    check: Final[storepkg.singleton.IReader[Check]]
    calibration: Final[calpkg.IReader]


class RW(Protocol):
    check: Final[storepkg.singleton.IWriter[Check]]
    calibration: Final[calpkg.IWriter]


class IDatastore(storepkg.IDatastore[RO, RW], Protocol):
    pass


@dataclass(kw_only=True, slots=True, frozen=True)
class SavedEvent:
    check: Check


@dataclass(kw_only=True, slots=True)
class Service:
    datastore: Final[IDatastore]
    machine: Final[IMachine]
    on_saved: Final[Emitter[SavedEvent]] = field(default_factory=Emitter)
    on_done: Final[Callable[[], None]] | None = None

    def get(self) -> Check:
        with self.datastore.ro() as ds:
            return ds.check.get()

    @contextmanager
    def _mut(self):
        with self.datastore.rw() as ds:
            check = ds.check.get()

            def notify() -> None:
                ds.check.save(check)
                self.on_saved.emit(SavedEvent(check=ds.check.get()))

            yield check, ds, notify

            notify()

    def start(self) -> Check:
        with self._mut() as (check, ds, _):
            calibration = ds.calibration.get()
            assert calibration is not None
            check.start(calibration=calibration)
            return check

    def move_to_park(self) -> Check:
        with self._mut() as (check, _, notify):
            check.stop_viewing()
            notify()

            self.machine.move_to_park()

            return check

    def view_item(self, key: ViewableItemAndView | ViewableItemKey) -> Check:
        with self._mut() as (check, _, notify):
            _, view, position = check.start_viewing(key)
            notify()

            if position is None:
                self.move_to_park()
                return check

            match view:
                case "head":
                    self.machine.move_head(
                        position.xy,
                    )
                case "left" | "right":
                    self.machine.move_nozzle(
                        view,
                        position,
                    )

            return check

    def confirm(self) -> Check:
        with self._mut() as (check, _, _):
            if check.is_viewing:
                self.move_to_park()

            check.confirm()

        if self.on_done:
            self.on_done()

        return check
