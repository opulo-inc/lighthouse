# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.job.models import Feeder
from glimmer.dogfood2.app.preflight.check_feeder import CheckFeederService

from .machine_service import IMachineService
from .model import CheckFeeders


@dataclass(kw_only=True, slots=True)
class CheckFeedersService(ChangeNotifier):
    check: Final[CheckFeeders]
    machine: Final[IMachineService]

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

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
        if not self.check.is_checking:
            return None

        check_feeder = self.check.current_check_feeder

        if check_feeder is None:
            return None

        service = CheckFeederService(
            machine=self.machine,
            check=check_feeder,
        )

        return service

    def confirm(self):
        self.check.confirm()

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()
