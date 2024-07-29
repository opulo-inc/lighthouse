# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Prototype implementation of an asyncio-based Fura host.

Runs the event loop in a separate thread, relays events and commands to the
thread via loop.call_soon_threadsafe().
"""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from inspect import iscoroutinefunction
from types import SimpleNamespace
from typing import Protocol, override

from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.threading.promise import Promise

from .core import HandlerRegistry, run_command_handler_with_executor, run_event_handlers_with_executor
from .fura import Fura
from .types import (
    IServiceContext,
    IServiceHost,
)


class IAsyncIOServiceContextCallbacks(Protocol):
    async def async_run(self) -> None: ...
    async def async_start(self) -> None: ...
    async def async_stop(self) -> None: ...
    def call_soon(self, coro: Coroutine) -> Promise: ...


class IAsyncIOServiceContext(IServiceContext, IAsyncIOServiceContextCallbacks):
    pass


class AsyncIOServiceHost(IServiceHost):
    def __init__(self, thread: RunnerThread, get_callbacks: Callable[..., IAsyncIOServiceContextCallbacks]):
        super().__init__()
        self.registry = HandlerRegistry()
        self.get_callbacks = get_callbacks
        self.thread = thread

    @override
    def start(self):
        if self.thread.is_alive:
            return True

        self.thread.start()
        self.thread.run_in_loop(self.get_callbacks().async_start())

        return True

    @override
    def stop(self):
        if self.thread.stopped:
            return True

        self._is_shutting_down = True
        self.thread.run_in_loop(self.get_callbacks().async_stop())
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

    def call_soon(self, coro):
        if self.thread.loop.is_closed():
            p = Promise()
            _ = p.cancel("event loop closed")
            return p

        fut = self.thread.run_in_loop_future(coro)
        return Promise.from_future(fut)

    def _executor(self, handler, *args, **kwargs) -> Promise:
        if iscoroutinefunction(handler):
            return self.call_soon(handler(*args, **kwargs))

        _, call = Promise.from_callable(handler, *args, **kwargs)
        return call()

    @override
    def handle_event(self, name: str, *args, **kwargs):
        handlers = self.registry.get_event_handlers(name)

        return run_event_handlers_with_executor(
            event_name=name,
            event_args=args,
            event_kwargs=kwargs,
            handlers=handlers,
            executor=self._executor,
        )

    @override
    def handle_command(self, name, *args, **kwargs):
        handler = self.registry.get_command_handler(name)

        return run_command_handler_with_executor(
            command_name=name,
            command_args=args,
            command_kwargs=kwargs,
            handler=handler,
            executor=self._executor,
        )

    @override
    def list_commands(self):
        return self.registry.list_command_handlers()


def create_asyncio_service(fura: Fura, name: str) -> IAsyncIOServiceContext:
    state = SimpleNamespace()

    async def _run():
        await state.context.async_run()

    thread = RunnerThread(
        _run,
        name=name,
    )
    host = AsyncIOServiceHost(thread, lambda: state.context)

    state.context = context = _AsyncIOServiceContext(
        name=name,
        listen=host.registry.add_event_handler,
        register_command=host.registry.add_command_handler,
        fire_event=fura.fire_event,
        execute_command=fura.execute_command,
        call_soon=host.call_soon,
    )

    fura.add_service(host)

    return context


class _AsyncIOServiceContext(IAsyncIOServiceContext):
    def __init__(self, name: str, fire_event, listen, register_command, execute_command, call_soon):
        super().__init__()
        self.name = name
        self.listen = listen
        self.register_command = register_command
        self.fire_event = fire_event
        self.execute_command = execute_command
        self.call_soon = call_soon
        self.async_run = _async_noop
        self.async_start = _async_noop
        self.async_stop = _async_noop


async def _async_noop(*_, **__):
    pass
