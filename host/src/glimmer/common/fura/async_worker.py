# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from inspect import iscoroutinefunction
from types import SimpleNamespace
from typing import Any, override

from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.threading.promise import Promise

from .core import HandlerRegistry, HandlerRegistryExecutor
from .fura import Fura
from .types import (
    IWorker,
    IWorkerContext,
)


class AsyncWorker(IWorker):
    """Prototype implementation of an asyncio-based Fura worker.

    Runs the event loop in a separate thread, relays events and commands to the
    thread via loop.call_soon_threadsafe(). The loop otherwise remains alive via
    a task that calls `asyncio.sleep(...)` in a while loop.
    """

    def __init__(
        self,
        thread: RunnerThread,
    ):
        super().__init__()
        self.registry = HandlerRegistry()
        self.thread = thread
        self._executor = HandlerRegistryExecutor(self.registry, self._execute)

    @override
    def start(self):
        if self.thread.is_alive:
            return True

        self.thread.start()

        return True

    @override
    def stop(self):
        if self.thread.stopped:
            return True

        self.thread.stop()

        return True

    @property
    @override
    def is_running(self):
        return self.thread.is_alive

    @property
    @override
    def is_stopped(self):
        return self.thread.stopped

    @property
    @override
    def has_error(self):
        return self.thread.promise.error

    @override
    def call_soon[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        async def runner():
            return fn(*fn_args, **fn_kwargs)

        return self.run_soon(runner())

    @override
    def call_later[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        return self.call_soon(fn, *fn_args, **fn_kwargs)

    def run_soon(self, coro: Coroutine) -> Promise:
        fut = self.thread.run_in_loop_future(coro)
        return Promise.from_future(fut)

    def _execute(self, handler: Callable[..., Any], *args, **kwargs) -> Promise:
        if iscoroutinefunction(handler):
            return self.run_soon(handler(*args, **kwargs))

        return self.call_soon(handler, *args, **kwargs)

    @override
    def handle_event(self, name: str, *args, **kwargs):
        return self._executor.handle_event(name, *args, **kwargs)

    @override
    def handle_command(self, name, *args, **kwargs):
        return self._executor.handle_command(name, *args, **kwargs)

    @override
    def list_commands(self):
        return self.registry.list_command_handlers()


def create_async_worker(fura: Fura, name: str) -> AsyncWorkerContext:
    state = SimpleNamespace()

    async def _run():
        while True:  # noqa: ASYNC110
            await asyncio.sleep(60)

    thread = RunnerThread(
        _run,
        name_=name,
    )
    worker = AsyncWorker(thread)

    state.context = context = AsyncWorkerContext(
        name=name,
        listen=worker.registry.add_event_handler,
        register_command=worker.registry.add_command_handler,
        fire_event=fura.fire_event,
        execute_command=fura.execute_command,
        call_soon=worker.call_soon,
        call_later=worker.call_later,
        run_soon=worker.run_soon,
    )

    fura.add_worker(worker)

    return context


class AsyncWorkerContext(IWorkerContext):
    def run_soon(self, coro: Coroutine) -> Promise: ...

    def __init__(
        self,
        *,
        name: str,
        fire_event,
        listen,
        register_command,
        execute_command,
        call_soon,
        call_later,
        run_soon,
    ):
        super().__init__()
        self.name = name
        self.listen = listen
        self.register_command = register_command
        self.fire_event = fire_event
        self.execute_command = execute_command
        self.call_soon = call_soon
        self.run_soon = run_soon
        self.call_later = call_later
