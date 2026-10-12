# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.result import Ok
from glimmer.dogfood.app import settings
from glimmer.dogfood.common import store

from .machine import IMachine
from .model import Check

type IStore = store.singleton.IStore[Check]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore]
    machine: Final[IMachine]
    settings: Final[settings.Service]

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
            port = self.settings.simplified().serial_port
            status = self.machine.connection_status()

            check.start(
                port=port,
                status=status,
            )
            notify()

            return check

    def connect(self, port: str | None = None) -> Check:
        with self._mut() as (check, notify):
            check.start_connecting(port=port)
            notify()

            result = self.machine.connect(port=port)

            check.finish_connecting(result=result)

            match result:
                case Ok():
                    settings = self.settings.simplified()
                    settings.serial_port = port
                    self.settings.save(settings)
                case _:
                    pass

            return check

    def confirm(self) -> Check:
        with self._mut() as (check, _):
            check.confirm()

        self.on_done.emit(check)

        return check
