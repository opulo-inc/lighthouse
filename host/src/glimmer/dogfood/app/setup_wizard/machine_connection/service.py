# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.result import Ok
from glimmer.dogfood.app import settings

from .machine import IMachine
from .model import Check


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    settings: Final[settings.Service]
    autoconfig: Final[settings.Autoconfig]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    _check: Check = field(init=False, repr=False, default_factory=Check)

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
            status = self.machine.connection_status()

            check.start(
                port=settings.serial_port,
                status=status,
            )

            return check

    def find(self):
        port = self.autoconfig.find_serial_port()
        return self.connect(port)

    def connect(self, port: str | None = None) -> Check:
        with self._mut() as check:
            check.start_connecting(port=port)
            self._notify()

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
        with self._mut() as check:
            check.confirm()

        self.on_done.emit(check)

        return check
