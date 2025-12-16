# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.dogfood.app.job.models import Feeder
from glimmer.dogfood.app.preflight.check_feeder import CheckFeeder, CheckFeederService

from .machine_service import IMachineService
from .model import CheckFeeders


@dataclass(kw_only=True, slots=True)
class CheckFeedersService(ChangeNotifier):
    check: CheckFeeders
    machine: IMachineService

    was_skipped: bool = field(init=False, default=False)

    on_check_feeder_complete: Final[Emitter[CheckFeeder]] = field(init=False, repr=False, default_factory=Emitter)
    """Fired every time a single feeder is done"""

    on_complete: Final[Emitter[CheckFeeders]] = field(init=False, repr=False, default_factory=Emitter)
    """Fired once all feeders are done"""

    @classmethod
    def create(cls, feeders: Iterable[Feeder], *, machine: IMachineService):
        return cls(
            check=CheckFeeders(feeders=list(feeders)),
            machine=machine,
        )

    @notify_listeners
    def prepare(self):
        self.check.start_preparing()
        self.notify_listeners()

        present_feeders = self.machine.initialize_feeders()

        self.check.finish_preparing(present_feeders=present_feeders)

    @notify_listeners
    def start_checking(self):
        self.check.start_checking()

    @property
    def current_check_feeder_service(self) -> CheckFeederService | None:
        checks = self.check

        if not checks.is_checking:
            return None

        check = checks.current_check_feeder

        if check is None:
            return None

        service = CheckFeederService(
            machine=self.machine,
            check=check,
        )

        service.on_complete.add_listener(self._handle_check_feeder_complete)

        return service

    def _handle_check_feeder_complete(self, check_feeder: CheckFeeder):
        self.on_check_feeder_complete.fire(check_feeder)
        self.notify_listeners()

    @notify_listeners
    def skip(self):
        self.check.skip()
        self.on_complete.fire(self.check)

    @notify_listeners
    def confirm(self):
        self.check.confirm()
        self.on_complete.fire(self.check)
