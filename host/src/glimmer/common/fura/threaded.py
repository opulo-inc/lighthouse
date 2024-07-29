# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from __future__ import annotations

from typing import override

from glimmer.common.threading.base import BaseThread
from glimmer.common.threading.deferred import AbstractDispatcher, SequentialDispatcher, create_dispatcher_thread

from .core import HandlerRegistry, HandlerRegistryExecutor
from .fura import Fura
from .types import (
    IServiceContext,
    IServiceHost,
    SimpleServiceContext,
)


class ThreadedServiceHost(IServiceHost):
    """A host that runs the service within its own thread."""

    def __init__(self, thread: BaseThread, dispatcher: AbstractDispatcher):
        super().__init__()
        self.thread = thread
        self.dispatcher = dispatcher
        self.registry = HandlerRegistry()
        self._executor = HandlerRegistryExecutor(self.registry, self.dispatcher.defer)

    @override
    def start(self):
        if not self.thread.is_alive:
            self.thread.start()
        return True

    @override
    def stop(self):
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
    def handle_event(self, name: str, *args, **kwargs):
        return self._executor.handle_event(name, *args, **kwargs)

    @override
    def handle_command(self, name, *args, **kwargs):
        return self._executor.handle_command(name, *args, **kwargs)

    @override
    def list_commands(self):
        return self.registry.list_command_handlers()


def create_threaded_service(fura: Fura, name: str) -> IServiceContext:
    # TODO: If this is done after start() is called, then the service's thread is never started. Should we warn/error/support
    # that?

    dispatcher = SequentialDispatcher()
    thread = create_dispatcher_thread(dispatcher, name=name)
    service = ThreadedServiceHost(thread, dispatcher)

    fura.add_service(service)

    return SimpleServiceContext(
        name=name,
        listen=service.registry.add_event_handler,
        register_command=service.registry.add_command_handler,
        fire_event=fura.fire_event,
        execute_command=fura.execute_command,
    )
