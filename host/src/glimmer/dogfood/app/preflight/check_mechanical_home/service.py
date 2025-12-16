# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners

from .machine_service import IMachineService
from .model import CheckMechanicalHome, State


@dataclass(kw_only=True, slots=True)
class CheckMechanicalHomeService(ChangeNotifier):
    machine: Final[IMachineService]
    check: Final[CheckMechanicalHome] = field(default_factory=CheckMechanicalHome)

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @notify_listeners
    def start(self):
        was_previously_homed = self.machine.is_mechanically_homed()

        self.check.start(was_previously_homed=was_previously_homed)

        if self.check.state == State.PREPARING:
            self.prepare()

    @notify_listeners
    def prepare(self):
        self.check.start_preparing()
        self.notify_listeners()

        self.machine.prepare_for_mechanical_home()

        self.check.finish_preparing()

    @notify_listeners
    def home(self):
        if self.check.state == State.ERRORED:
            self.prepare()

        self.check.start_homing()
        self.notify_listeners()

        result = self.machine.mechanical_home()

        self.check.finish_homing(result=result)

    def confirm(self):
        self.check.confirm()

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()
