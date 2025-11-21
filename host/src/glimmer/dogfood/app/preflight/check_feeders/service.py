# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood.app.preflight.check_feeder.service import CheckFeederService

from .model import CheckFeeders
from .provider import IProvider
from .repository import CheckFeederRepository, IRepository


@dataclass(kw_only=True, slots=True)
class CheckFeedersService(ChangeNotifier):
    provider: IProvider
    repository: IRepository

    check_feeders: CheckFeeders = field(init=False)
    was_skipped: bool = field(init=False, default=False)

    def __post_init__(self):
        self.check_feeders = self.repository.get()

    @notify_listeners
    def skip(self):
        self.check_feeders.skip()
        self.repository.save()

    @notify_listeners
    def prepare(self):
        self.check_feeders.as_preparing()
        self.notify_listeners()

        present_feeders = self.provider.initialize_feeders()

        self.check_feeders.as_prepared(present_feeders=present_feeders)

        if not self.check_feeders.is_optional:
            self.start_checking()

    @notify_listeners
    def start_checking(self):
        self.check_feeders.as_checking()

    @property
    def current_check(self) -> CheckFeederService | None:
        if not self.check_feeders.is_checking:
            return None

        check = self.check_feeders.current_check

        if check is None:
            return None

        return CheckFeederService(
            provider=self.provider,
            repository=CheckFeederRepository(
                parent=self.repository,
                check=check,
            ),
        )

    @notify_listeners
    def confirm(self):
        self.check_feeders.confirm()
        self.repository.save()
