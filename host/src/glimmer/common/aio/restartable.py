# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from typing import NoReturn

from glimmer.common import logging

from .tasks import cancel_and_wait, sleep_forever

type CoroutineFunction = Callable[..., Coroutine]


class Restartable:
    """Helper for managing a long-running coroutine that may need to be restarted with different arguments.

    This is useful in situations such as a long-running background process that takes some configuration. The
    process can be started with some initial config and then later "restarted" with new configuration. This helper
    simplifies managing the async tasks required to do all that.
    """

    def __init__(self, run_fn: Callable[..., Coroutine], loop: asyncio.AbstractEventLoop | None = None):
        super().__init__()
        if loop is None:
            loop = asyncio.get_running_loop()

        self._loop = loop
        self._log = logging.bind(prefix="aio.task")

        self._group = asyncio.TaskGroup()
        self._run_fn = run_fn
        self._run_task: asyncio.Task | None = None
        self._started = asyncio.Event()

    async def __call__(self) -> NoReturn:
        return await self._coro()

    async def _coro(self) -> NoReturn:
        async with self._group:
            self._started.set()
            self._group.create_task(self._sentinel())

    def is_running(self) -> bool:
        return self._run_task is not None and not self._run_task.done()

    async def ready(self):
        await self._started.wait()

    def restart(self, *args, **kwargs):
        assert self._started.is_set()
        return self._group.create_task(self._restart(*args, **kwargs))

    async def _restart(self, *args, **kwargs) -> None:
        # TODO: Handle _restart() already running?
        await self._stop()
        self._run_task = self._group.create_task(self._run_fn(*args, **kwargs))

    def stop(self):
        assert self._started.is_set()
        return self._group.create_task(self._stop())

    async def _stop(self):
        if self._run_task is None:
            return

        if self._run_task.done():
            return

        await cancel_and_wait(self._run_task, loop=self._loop)

    async def _sentinel(self) -> NoReturn:
        await sleep_forever()
