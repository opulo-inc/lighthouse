# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.dogfood.app.preflight.check_feeder.model import CheckFeeder
from glimmer.dogfood.app.preflight.check_feeder.repository import IRepository as ICheckFeederRepository

from .model import CheckFeeders


class IRepository(Protocol):
    def get(self) -> CheckFeeders: ...
    def save(self) -> None: ...


@dataclass(frozen=True, slots=True, kw_only=True)
class CheckFeederRepository(ICheckFeederRepository):
    parent: IRepository
    check: CheckFeeder

    @override
    def get(self) -> CheckFeeder:
        return self.check

    @override
    def save(self):
        self.parent.save()


@dataclass
class RepositoryStub(ChangeNotifier, IRepository):
    check_feeders_: CheckFeeders | None = None
    save_count_: int = field(init=False, default=0)

    @override
    def get(self):
        assert self.check_feeders_ is not None
        return self.check_feeders_

    @override
    def save(self):
        self.save_count_ += 1
        self.notify_listeners()
