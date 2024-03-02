# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import threading
from asyncio.runners import _cancel_all_tasks  # type: ignore
from collections.abc import Callable, Mapping
from typing import Any

from glimmer.deferred.promise import Promise
from glimmer.threading.promised import PromisedThread


class RunnerThread:
    __slots__ = ["name", "loop", "thread", "promise", "_main_fn", "_main_args", "_main_kwargs", "_main_task"]

    """A basic worker thread that handles running an asyncio event loop.

    Largely based on asyncio.Runner, just re-arranged for threading.
    """

    def __init__(self, *, name=None, loop=None):
        self.name = name
        if loop is None:
            loop = asyncio.new_event_loop()
        self.loop = loop
        self.thread: PromisedThread | None = None
        self.promise: Promise | None = None
        self._main_fn: Callable | None = None
        self._main_args = None
        self._main_kwargs: Mapping[str, Any] | None = None
        self._main_task: asyncio.Task | None = None

    def _thread_main(self, *args, **kwargs):
        assert self._main_args is not None
        assert self._main_kwargs is not None
        assert self._main_fn is not None
        assert self.loop is not None
        assert self.thread is not None
        assert threading.current_thread() is self.thread

        cancelled = False

        asyncio.set_event_loop(self.loop)
        self._main_task = self.loop.create_task(self._main_fn(*self._main_args, **self._main_kwargs))

        # Release references
        self._main_kwargs = None
        self._main_args = None
        self._main_kwargs = None

        try:
            self.loop.run_until_complete(self._main_task)
        except asyncio.CancelledError:
            cancelled = True

        self.loop.run_until_complete(self.loop.shutdown_asyncgens())
        _cancel_all_tasks(self.loop)
        self.loop.close()

        if cancelled:
            raise asyncio.CancelledError()

        return self._main_task.result()

    def start(self, main_fn, *main_args, **main_kwargs):
        assert self.thread is None

        self._main_fn = main_fn
        self._main_args = main_args
        self._main_kwargs = main_kwargs

        if self.name is None:
            self.name = repr(self._main_fn)

        self.thread = PromisedThread(target=self._thread_main)
        self.promise = self.thread.promise
        self.thread.start()

        return self.promise

    def stop(self, timeout: float | None = None):
        assert self.thread is not None
        assert self._main_task is not None

        if self.loop and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self._main_task.cancel)

        try:
            self.thread.join(timeout=timeout)
        finally:
            self.thread = None
            self.loop = None
            self._main_task = None

    def result(self, timeout: float | None = None):
        assert self.promise is not None
        return self.promise.result(timeout=timeout)
