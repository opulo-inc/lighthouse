# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, IListenable


class ICheckRepository[T](IListenable, Protocol):
    def get(self) -> T: ...
    def save(self) -> None: ...


@dataclass
class CheckRepositoryStub[T](ChangeNotifier, ICheckRepository):
    value: T

    @override
    def get(self) -> T:
        return self.value

    @override
    def save(self):
        self.notify_listeners()
