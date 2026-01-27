# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass, field
from typing import Any

from glimmer.common import jsonrpc


@dataclass(kw_only=True, slots=True)
class CapturedNotifications:
    all: list[jsonrpc.Notification] = field(default_factory=list)

    def add(self, notification: jsonrpc.Notification):
        self.all.append(notification)

    def reset(self):
        self.all.clear()

    def last(self) -> jsonrpc.Notification | None:
        return self.all[-1] if self.all else None

    def __len__(self) -> int:
        return len(self.all)

    def __iter__(self):
        return iter(self.all)

    def of_method(self, method: str) -> list[jsonrpc.Notification]:
        return [n for n in self.all if n.method == method]

    def filter(
        self,
        *,
        fn: Callable[[jsonrpc.Notification], bool],
        method: str | None = None,
        params: Sequence[str] | None = None,
    ) -> Iterable[jsonrpc.Notification]:
        for item in self.all:
            if method is not None and item.method != method:
                continue

            if params is not None:
                if not isinstance(item.params, dict):
                    continue

                if not all(param in item.params for param in params):
                    continue

            if not fn(item):
                continue

            yield item

    def pluck[T = Any](
        self,
        name: str | int = 0,
        *,
        method: str | None = None,
        type: type[T] | None = None,
    ) -> list[T]:
        """
        Params:
            name: The name of the parameter to pluck.
            type: Optional type to filter by.
        """

        def gen():
            for notification in self.all:
                if method is not None and notification.method != method:
                    continue

                value = None
                params = notification.params

                match name, params:
                    case str(), Mapping():
                        value = params.get(name)
                    case int(), Sequence():
                        with suppress(IndexError):
                            value = params[name]
                    case _:
                        continue

                if value is None:
                    continue

                if type is None:
                    yield value
                    continue

                if isinstance(value, type):
                    yield value

        return list(gen())
