# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.dogfood.common import store

from .machine import IMachine
from .model import Check, State

type IStore = store.singleton.IStore[Check]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[IMachine]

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

        self.on_done.emit(check)

        return check

    def skip(self) -> Check:
        with self._mut() as (check, _):
            check.skip()

        self.on_done.emit(check)

        return check
