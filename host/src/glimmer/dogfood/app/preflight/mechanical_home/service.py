# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Event
from glimmer.dogfood.common import store as storepkg

from .machine import IMachine
from .model import Check, State


class IDatastore(Protocol):
    class RO(Protocol):
        check: Final[storepkg.singleton.IReader[Check]]

    class RW(Protocol):
        check: Final[storepkg.singleton.IWriter[Check]]

    @contextmanager
    def ro(self) -> Generator[RO]: ...

    @contextmanager
    def rw(self) -> Generator[RW]: ...


@dataclass(kw_only=True, slots=True, frozen=True)
class SavedEvent:
    check: Check


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    datastore: Final[IDatastore]
    on_done: Final[Callable[[], None]] | None = None
    on_saved: Final[Event[SavedEvent]] = field(default_factory=Event)

    def get(self) -> Check:
        with self.datastore.ro() as ds:
            return ds.check.get()

    @contextmanager
    def _mut(self) -> Generator[tuple[Check, Callable[[], None]]]:
        with self.datastore.rw() as ds:
            check = ds.check.get()

            def notify():
                ds.check.save(check)
                self.on_saved.emit(SavedEvent(check=check))

            yield check, notify

            notify()

    def start(self) -> Check:
        with self._mut() as (check, notify):
            was_previously_homed = self.machine.is_mechanically_homed()

            check.start(was_previously_homed=was_previously_homed)
            notify()

            if check.state == State.PREPARING:
                self.prepare()

            return check

    def prepare(self) -> Check:
        with self._mut() as (check, notify):
            check.start_preparing()
            notify()

            self.machine.prepare_for_mechanical_home()
            check.finish_preparing()

            return check

    def home(self) -> Check:
        with self._mut() as (check, notify):
            if check.state == State.FAILED:
                self.prepare()

            check.start_homing()
            notify()

            # This can take 30s or so.
            result = self.machine.mechanical_home()

            check.finish_homing(result=result)

            return check

    def confirm(self) -> Check:
        with self._mut() as (check, _):
            check.confirm()

        if self.on_done:
            self.on_done()

        return check

    def skip(self) -> Check:
        with self._mut() as (check, _):
            check.skip()

        if self.on_done:
            self.on_done()

        return check
