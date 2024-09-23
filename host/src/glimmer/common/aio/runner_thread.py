# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
from asyncio.runners import _cancel_all_tasks  # type: ignore
from collections.abc import Coroutine
from contextlib import suppress
from typing import override

from glimmer.common.threading import BaseThread


class RunnerThread(BaseThread):
    """A basic worker thread that handles running an asyncio event loop.

    Largely based on asyncio.Runner, just re-arranged for threading.
    """

    loop: asyncio.AbstractEventLoop
    _main_task: asyncio.Task | None = None

    def __init__(
        self,
        fn,
        args=(),
        kwargs=None,
        *,
        name: str | None = None,
        daemon: bool = False,
        loop: asyncio.AbstractEventLoop | None = None,
    ):
        super().__init__(fn, args, kwargs, name=name, daemon=daemon)

        if loop is None:
            loop = asyncio.new_event_loop()

        self.loop = loop

    @override
    def _main(self):
        if self.promise.cancelled:
            return

        asyncio.set_event_loop(self.loop)
        self._main_task = self.loop.create_task(self._fn(*self._args, **self._kwargs))

        # Release references
        self._fn, self._args, self._kwargs = (None, None, None)  # type: ignore

        result = None
        try:
            result = self.loop.run_until_complete(self._main_task)

        except asyncio.CancelledError:
            _ = self.promise.cancel()

        except BaseException as err:  # noqa: BLE001
            self.promise.reject(err)

        finally:
            if not self._main_task.done():
                self._main_task.cancel()

            with suppress(asyncio.CancelledError):
                self.loop.run_until_complete(self._main_task)

            self.loop.run_until_complete(self.loop.shutdown_asyncgens())
            self.loop.run_until_complete(self.loop.shutdown_default_executor())

            _cancel_all_tasks(self.loop)
            self.loop.close()

        if not self.promise.settled:
            self.promise.resolve(result)

    @override
    def stop(self, timeout: float | None = None):
        if self._main_task and self.loop and not self.loop.is_closed():
            _ = self.loop.call_soon_threadsafe(self._main_task.cancel)

        try:
            super().stop(timeout=timeout)
        finally:
            # Release references
            del self.loop
            del self._main_task

    def run_in_loop(self, coro: Coroutine):
        return self.run_in_loop_future(coro).result()

    def run_in_loop_future(self, coro: Coroutine):
        return asyncio.run_coroutine_threadsafe(coro, self.loop)
