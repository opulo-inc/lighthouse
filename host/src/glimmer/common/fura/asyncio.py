# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Prototype implementation of an asyncio-based Fura host.

Runs the event loop in a separate thread, relays events and commands to the
thread via loop.call_soon_threadsafe(). The loop otherwise remains alive via
a task that calls `asyncio.sleep(...)` in a while loop.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from inspect import iscoroutinefunction
from types import SimpleNamespace
from typing import Any, Protocol, override

from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.threading.promise import Promise

from .core import HandlerRegistry, HandlerRegistryExecutor
from .fura import Fura
from .types import (
    IServiceContext,
    IServiceHost,
)


class IAsyncIOServiceContextCallbacks(Protocol):
    def run_soon(self, coro: Coroutine) -> Promise: ...


class IAsyncIOServiceContext(IServiceContext, IAsyncIOServiceContextCallbacks):
    pass


class AsyncIOServiceHost(IServiceHost):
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

    def run_soon(self, coro: Coroutine) -> Promise:
        if self.is_stopped or self.thread.loop.is_closed():
            p = Promise()
            _ = p.cancel("event loop closed")
            return p

        fut = self.thread.run_in_loop_future(coro)
        return Promise.from_future(fut)

    def _execute(self, handler: Callable[..., Any], *args, **kwargs) -> Promise:
        if iscoroutinefunction(handler):
            return self.run_soon(handler(*args, **kwargs))

        return Promise.from_callable(handler, *args, **kwargs)

    @override
    def handle_event(self, name: str, *args, **kwargs):
        return self._executor.handle_event(name, *args, **kwargs)

    @override
    def handle_command(self, name, *args, **kwargs):
        return self._executor.handle_command(name, *args, **kwargs)

    @override
    def list_commands(self):
        return self.registry.list_command_handlers()


def create_asyncio_service(fura: Fura, name: str) -> IAsyncIOServiceContext:
    state = SimpleNamespace()

    async def _run():
        while True:  # noqa: ASYNC110
            await asyncio.sleep(60)

    thread = RunnerThread(
        _run,
        name=name,
    )
    host = AsyncIOServiceHost(thread)

    state.context = context = _AsyncIOServiceContext(
        name=name,
        listen=host.registry.add_event_handler,
        register_command=host.registry.add_command_handler,
        fire_event=fura.fire_event,
        execute_command=fura.execute_command,
        run_soon=host.run_soon,
    )

    fura.add_service(host)

    return context


class _AsyncIOServiceContext(IAsyncIOServiceContext):
    def __init__(self, *, name: str, fire_event, listen, register_command, execute_command, run_soon):
        super().__init__()
        self.name = name
        self.listen = listen
        self.register_command = register_command
        self.fire_event = fire_event
        self.execute_command = execute_command
        self.run_soon = run_soon
