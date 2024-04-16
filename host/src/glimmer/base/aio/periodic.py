# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any


async def periodic(interval: float, fn: Callable[..., Awaitable[Any]], **kwargs):
    """Calls a coroutine periodically.

    Note: this does *not* account for the time it takes to run the coroutine,
    so it will not be called exactly every `interval` seconds.
    """
    while True:
        await asyncio.sleep(interval)
        await fn(**kwargs)


def call_periodically(
    interval: float, fn: Callable[..., Awaitable[Any]], *, loop: asyncio.AbstractEventLoop | None = None, **kwargs
):
    if loop is None:
        loop = asyncio.get_running_loop()

    task = loop.create_task(periodic(interval, fn=fn, **kwargs))

    return task
