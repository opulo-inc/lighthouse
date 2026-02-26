# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import Any, SupportsIndex, overload

from glimmer.common import jsonrpc


@contextlib.asynccontextmanager
async def capture_notifications(
    stream: AsyncGenerator[jsonrpc.Notification], notifications: CapturedNotifications
) -> AsyncGenerator[None]:
    """Context manager that records all notifications emitted by the given stream in the provided `CapturedNotifications` instance."""

    async def _listener():
        async for notification in stream:
            notifications.add(notification)

    async with asyncio.TaskGroup() as tg:
        listener = tg.create_task(_listener())

        try:
            yield
        finally:
            listener.cancel()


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
    ) -> list[T]:
        def gen():
            for notification in self.all:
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

    async def wait(self, count: int | None = None):
        # Keep yielding to the event loop until we've seen all notifications that have been emitted so far or until
        # count notifications have been seen, whichever is greater.
        last_count = len(self)

        async with asyncio.timeout(3):
            while True:
                # yield a few times, allowing the event loop both run pending enqueues and then switch back to the async
                # generator that consumes the queue.
                for _ in range(4):
                    await asyncio.sleep(0)

                new_count = len(self)

                if count is None:
                    if new_count == last_count:
                        break
                elif new_count >= count:
                    break

                last_count = new_count
