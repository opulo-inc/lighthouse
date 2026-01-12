# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.dogfood2.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    repository: Final[ICheckRepository[Check]]
    on_done: Final[Callable[[], None]] | None = None

    def start(self):
        check = self.repository.get()
        was_previously_homed = self.machine.is_mechanically_homed()

        check.start(was_previously_homed=was_previously_homed)
        self.repository.save()

        if check.state == State.PREPARING:
            self.prepare()

    def prepare(self):
        check = self.repository.get()
        check.start_preparing()
        self.repository.save()

        self.machine.prepare_for_mechanical_home()
        check.finish_preparing()
        self.repository.save()

    def home(self):
        check = self.repository.get()

        if check.state == State.FAILED:
            self.prepare()

        check.start_homing()
        self.repository.save()

        result = self.machine.mechanical_home()

        check.finish_homing(result=result)
        self.repository.save()

    def confirm(self):
        check = self.repository.get()
        check.confirm()
        self.repository.save()
        self._notify_done()

    def skip(self):
        check = self.repository.get()
        check.skip()
        self.repository.save()
        self._notify_done()

    def _notify_done(self):
        if self.on_done:
            self.on_done()
