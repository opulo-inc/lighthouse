# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen

from .machine import IMachine
from .model import Check, State


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Check]]

    def get(self) -> Check: ...


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]

    on_changed: Final[Emitter[Check]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Check]] = field(default_factory=Emitter)

    _check: Check = field(default_factory=Check)

    def get(self) -> Check:
        return self._check

    @contextmanager
    def _mut(self) -> Generator[Check]:
        check = self.get()
        yield check
        self._notify()

    def _notify(self):
        self.on_changed.emit(self._check)

    def reset(self):
        self._check = Check()
        self._notify()

    def start(self) -> Check:
        with self._mut() as check:
            was_previously_homed = self.machine.is_mechanically_homed()

            check.start(was_previously_homed=was_previously_homed)

            if check.state == State.PREPARING:
                self._notify()
                self.prepare()

            return check

    def prepare(self) -> Check:
        with self._mut() as check:
            check.start_preparing()
            self._notify()

            self.machine.prepare_for_mechanical_home()
            check.finish_preparing()

            return check

    def home(self) -> Check:
        with self._mut() as check:
            if check.state == State.FAILED:
                self.prepare()

            check.start_homing()
            self._notify()

            # This can take 30s or so.
            result = self.machine.mechanical_home()

            check.finish_homing(result=result)

            return check

    def confirm(self) -> Check:
        with self._mut() as check:
            check.confirm()

        self.on_done.emit(check)

        return check

    def skip(self) -> Check:
        with self._mut() as check:
            check.skip()

        self.on_done.emit(check)

        return check
