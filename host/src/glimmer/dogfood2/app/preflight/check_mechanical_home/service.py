# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from .machine_service import IMachineService
from .model import CheckMechanicalHome, State
from .repository import ICheckMechanicalHomeRepository


@dataclass(kw_only=True, slots=True)
class CheckMechanicalHomeService:
    machine: Final[IMachineService]
    repository: Final[ICheckMechanicalHomeRepository]

    @property
    def check(self) -> CheckMechanicalHome:
        return self.repository.get()

    def start(self):
        was_previously_homed = self.machine.is_mechanically_homed()

        self.check.start(was_previously_homed=was_previously_homed)
        self.repository.save()

        if self.check.state == State.PREPARING:
            self.prepare()

    def prepare(self):
        self.check.start_preparing()
        self.repository.save()

        self.machine.prepare_for_mechanical_home()
        self.check.finish_preparing()
        self.repository.save()

    def home(self):
        if self.check.state == State.ERRORED:
            self.prepare()

        self.check.start_homing()
        self.repository.save()

        result = self.machine.mechanical_home()

        self.check.finish_homing(result=result)
        self.repository.save()

    def confirm(self):
        self.check.confirm()
        self.repository.save()

    def skip(self):
        self.check.skip()
        self.repository.save()

    def cancel(self):
        self.check.cancel()
        self.repository.save()
