# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners

from .machine_service import IMachineService
from .model import CheckMechanicalHome, State


@dataclass(kw_only=True, slots=True)
class CheckMechanicalHomeService(ChangeNotifier):
    machine: IMachineService

    check_mechanical_home: CheckMechanicalHome = field(init=False, default_factory=CheckMechanicalHome)

    @property
    def is_optional(self) -> bool:
        return self.check_mechanical_home.is_optional

    @notify_listeners
    def start(self):
        was_previously_homed = self.machine.is_mechanically_homed()
        self.check_mechanical_home.start(was_previously_homed=was_previously_homed)

        if self.check_mechanical_home.state == State.PREPARING:
            self.prepare()

    @notify_listeners
    def prepare(self):
        self.check_mechanical_home.start_preparing()
        self.notify_listeners()

        self.machine.prepare_for_mechanical_home()
        self.check_mechanical_home.finish_preparing()

    @notify_listeners
    def home(self):
        if self.check_mechanical_home.state == State.ERRORED:
            self.prepare()

        self.check_mechanical_home.start_homing()
        result = self.machine.mechanical_home()
        self.check_mechanical_home.finish_homing(result=result)

    @notify_listeners
    def confirm(self):
        self.check_mechanical_home.confirm()

    @notify_listeners
    def skip(self):
        self.check_mechanical_home.skip()
