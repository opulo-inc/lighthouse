# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.dogfood.app.preflight.check_feeder import CheckFeeder, CheckFeederService

from .machine_service import IMachineService
from .model import CheckFeeders


@dataclass(kw_only=True, slots=True)
class CheckFeedersService(ChangeNotifier):
    check_feeders: CheckFeeders
    machine: IMachineService

    was_skipped: bool = field(init=False, default=False)

    on_check_feeder_complete: Final[Emitter[CheckFeeder]] = field(init=False, repr=False, default_factory=Emitter)
    on_complete: Final[Emitter[CheckFeeders]] = field(init=False, repr=False, default_factory=Emitter)

    @notify_listeners
    def prepare(self):
        self.check_feeders.start_preparing()
        self.notify_listeners()

        present_feeders = self.machine.initialize_feeders()

        self.check_feeders.finish_preparing(present_feeders=present_feeders)

    @notify_listeners
    def start_checking(self):
        self.check_feeders.start_checking()

    @property
    def current_check(self) -> CheckFeederService | None:
        if not self.check_feeders.is_checking:
            return None

        check = self.check_feeders.current_check

        if check is None:
            return None

        service = CheckFeederService(
            machine=self.machine,
            check_feeder=check,
        )

        def handle_complete(check_feeder):
            self.on_check_feeder_complete.fire(check_feeder)
            self.notify_listeners()

        service.on_complete.add_listener(handle_complete)

        return service

    @notify_listeners
    def skip(self):
        self.check_feeders.skip()
        self.on_complete.fire(self.check_feeders)

    @notify_listeners
    def confirm(self):
        self.check_feeders.confirm()
        self.on_complete.fire(self.check_feeders)
