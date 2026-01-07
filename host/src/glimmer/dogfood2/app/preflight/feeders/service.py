# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.job.models import Feeder
from glimmer.dogfood2.app.preflight import feeder

from .machine import IMachine
from .model import Check


@dataclass(kw_only=True, slots=True)
class Service(ChangeNotifier):
    machine: Final[IMachine]
    check: Final[Check] = field(default_factory=Check)

    def __post_init__(self):
        self.check.add_listener(self.notify_listeners)

    @notify_listeners
    def prepare(self, feeders: Iterable[Feeder]):
        self.check.initialize(feeders)
        self.notify_listeners()

        present_feeders = self.machine.initialize_feeders()

        self.check.finish_preparing(present_feeders=present_feeders)

    @notify_listeners
    def start_checking(self):
        self.check.start_checking()

    @property
    def current_feeder(self) -> feeder.Service | None:
        if not self.check.is_checking:
            return None

        feeder_ = self.check.current_feeder

        if feeder_ is None:
            return None

        service = feeder.Service(
            machine=self.machine,
            check=feeder_,
        )

        return service

    def confirm(self):
        self.check.confirm()

    def skip(self):
        self.check.skip()

    def cancel(self):
        self.check.cancel()
