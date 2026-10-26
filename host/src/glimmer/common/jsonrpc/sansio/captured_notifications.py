# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, SupportsIndex, overload

from glimmer.common import jsonrpc


@dataclass(kw_only=True, slots=True)
class CapturedNotifications:
    all: list[jsonrpc.Notification] = field(default_factory=list)

    def add(self, notification: jsonrpc.Notification):
        self.all.append(notification)

    def reset(self):
        self.all.clear()

    @property
    def last(self) -> jsonrpc.Notification | None:
        return self.all[-1] if self.all else None

    def __len__(self) -> int:
        return len(self.all)

    def __iter__(self):
        return iter(self.all)

    @overload
    def __getitem__(self, index: SupportsIndex) -> jsonrpc.Notification: ...

    @overload
    def __getitem__(self, index: slice) -> list[jsonrpc.Notification]: ...

    def __getitem__(self, index: SupportsIndex | slice) -> jsonrpc.Notification | list[jsonrpc.Notification]:
        return self.all[index]

    def of_name(self, name: str) -> list[jsonrpc.Notification]:
        return [n for n in self.all if n.name == name]

    def of_type[T = Any](
        self,
        type: type[T],
        *,
        name: str | None = None,
    ) -> list[T]:
        def gen():
            for notification in self.all:
                if name is not None and notification.name != name:
                    continue

                value = notification.value

                if value is None:
                    continue

                if isinstance(value, type):
                    yield value

        return list(gen())

    def last_of_type[T = Any](
        self,
        type: type[T],
    ) -> T:
        return self.of_type(type)[-1]
