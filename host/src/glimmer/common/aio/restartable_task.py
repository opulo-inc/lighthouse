# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from contextvars import Context

from glimmer.common import logging

from .tasks import cancel_and_wait


class RestartableTask:
    """Helper for creating a long-running task that may need to be restarted with different arguments.

    This is useful in situations such as a long-running background process that takes some configuration. The
    process can be started with some initial config and then later "restarted" with new configuration. This helper
    simplifies managing the async tasks required to do all that.
    """

    def __init__(self, run_fn: Callable[..., Coroutine], loop: asyncio.AbstractEventLoop | None = None):
        super().__init__()
        if loop is None:
            loop = asyncio.get_running_loop()

        self._loop = loop
        self._run_fn = run_fn
        self._run_task: asyncio.Task | None = None
        self._log = logging.bind(prefix="aio.task")

        self._group = _SimpleTaskGroup(loop=self._loop)

    async def run(self):
        await self._group.run()

    def __await__(self):
        return self.run().__await__()

    def is_running(self) -> bool:
        return len(self._group.running_tasks()) > 0

    def cancel(self):
        return self._group.cancel()

    def restart(self, *args, **kwargs):
        _ = self._group.create_task(self._restart(*args, **kwargs))

    async def _restart(self, *args, **kwargs):
        # TODO: Handle _apply() already running?
        await self._cancel_run_task()
        self._run_task = self._group.create_task(self._run_fn(*args, **kwargs))

    async def _cancel_run_task(self):
        await cancel_and_wait(self._run_task, loop=self._loop)
        # TODO: Handle errors?


class _SimpleTaskGroup:
    def __init__(self, loop: asyncio.AbstractEventLoop):
        super().__init__()
        self.loop = loop
        self.tasks = set[asyncio.Task]()

        self._future = self.loop.create_future()
        self._log = logging.bind(prefix="aio.task")

    async def run(self):
        try:
            await self._future
        finally:
            await self._cancel_remaining()

    def __await__(self):
        return self.run().__await__()

    def cancel(self):
        return self._future.cancel()

    def running_tasks(self):
        return [task for task in self.tasks if not task.done()]

    def create_task(self, coro: Coroutine, *, name: str | None = None, context: Context | None = None):
        task = self.loop.create_task(coro, name=name, context=context)
        self.tasks.add(task)
        task.add_done_callback(self._handle_task_done)
        return task

    def _handle_task_done(self, task):
        if task not in self.tasks:
            self._log.error("task not in group", group=self, task=task)
            return

        self.tasks.remove(task)

        if task.cancelled():
            return

        if err := task.exception():
            if not self._future.done():
                self._future.set_exception(err)
            else:
                self._log.warning("group future already done but task raised exception", task=task)

    async def _cancel_remaining(self):
        remainder = self.running_tasks()
        await cancel_and_wait(*remainder, loop=self.loop)
