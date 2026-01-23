# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app.preflight.check_repository import ICheckRepository

from .machine import IMachine
from .model import Check, State

type Repository = ICheckRepository[Check]


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]
    check: Final[Repository]
    on_done: Final[Callable[[], None]] | None = None

    def start(self) -> Check:
        check = self.check.get()
        was_previously_homed = self.machine.is_mechanically_homed()

        check.start(was_previously_homed=was_previously_homed)
        self.check.save()

        if check.state == State.PREPARING:
            self.prepare()

        return check

    def prepare(self) -> Check:
        check = self.check.get()
        check.start_preparing()
        self.check.save()

        self.machine.prepare_for_mechanical_home()
        check.finish_preparing()
        self.check.save()

        return check

    def home(self) -> Check:
        check = self.check.get()

        if check.state == State.FAILED:
            self.prepare()

        check.start_homing()
        self.check.save()

        result = self.machine.mechanical_home()

        check.finish_homing(result=result)
        self.check.save()

        return check

    def confirm(self) -> Check:
        check = self.check.get()
        check.confirm()
        self.check.save()
        self._notify_done()
        return check

    def skip(self) -> Check:
        check = self.check.get()
        check.skip()
        self.check.save()
        self._notify_done()
        return check

    def _notify_done(self):
        if self.on_done:
            self.on_done()
