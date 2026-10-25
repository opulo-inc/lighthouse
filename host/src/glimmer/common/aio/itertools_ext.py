# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncGenerator, AsyncIterable, AsyncIterator
from typing import Any


async def aenumerate[V = Any](iterable: AsyncIterable[V], start=0):
    index = start
    async for value in iterable:
        yield index, value
        index += 1


async def amerge[V = Any](*streams: AsyncIterator[V]) -> AsyncGenerator[V]:
    """Merges multiple async iterators into a single stream of values as they arrive.

    See:
    - https://stackoverflow.com/questions/55299564/join-multiple-async-generators-in-python, which is the rough basis,
      though `asyncio.TaskGroup` makes implementation much, much easier.
    """

    q = asyncio.Queue(1)

    async def drain(stream: AsyncIterator):
        async for item in stream:
            await q.put(item)

    async with asyncio.TaskGroup() as tg:
        pending = set()

        def handle_drain_done(task: asyncio.Task):
            pending.remove(task)
            if not pending:
                q.shutdown()

        for stream in streams:
            task = tg.create_task(drain(stream))
            task.add_done_callback(handle_drain_done)
            pending.add(task)

        while pending:
            with contextlib.suppress(asyncio.QueueShutDown):
                item = await q.get()
                yield item
