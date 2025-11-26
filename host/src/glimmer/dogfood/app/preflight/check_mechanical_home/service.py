# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners

from .machine_service import IMachineService
from .model import CheckMechanicalHome, State


@dataclass(kw_only=True, slots=True)
class CheckMechanicalHomeService(ChangeNotifier):
    machine: IMachineService
    check_mechanical_home: CheckMechanicalHome

    @notify_listeners
    def start(self):
        m = self.check_mechanical_home

        was_previously_homed = self.machine.is_mechanically_homed()

        m.start(was_previously_homed=was_previously_homed)

        if m.state == State.PREPARING:
            self.prepare()

    @notify_listeners
    def prepare(self):
        m = self.check_mechanical_home

        m.start_preparing()
        self.notify_listeners()

        self.machine.prepare_for_mechanical_home()

        m.finish_preparing()

    @notify_listeners
    def home(self):
        m = self.check_mechanical_home

        if m.state == State.ERRORED:
            self.prepare()

        m.start_homing()
        self.notify_listeners()

        result = self.machine.mechanical_home()

        m.finish_homing(result=result)

    @notify_listeners
    def confirm(self):
        self.check_mechanical_home.confirm()

    @notify_listeners
    def skip(self):
        self.check_mechanical_home.skip()
