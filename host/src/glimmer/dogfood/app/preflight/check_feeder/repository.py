# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier

from .models import CheckFeeder


class IRepository(Protocol):
    def get(self) -> CheckFeeder: ...
    def save(self, check_feeder: CheckFeeder): ...


@dataclass
class RepositoryStub(ChangeNotifier, IRepository):
    check_feeder_: CheckFeeder | None = None
    save_count_: int = field(init=False, default=0)

    @override
    def get(self):
        assert self.check_feeder_ is not None
        return self.check_feeder_

    @override
    def save(self, check_feeder):
        self.check_feeder_ = check_feeder
        self.save_count_ += 1
        self.notify_listeners()
