# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from __future__ import annotations

from typing import override

from glimmer.common.threading.promise import Promise

from .core import HandlerRegistry, HandlerRegistryExecutor
from .fura import Fura
from .types import (
    IServiceContext,
    IServiceHost,
    SimpleServiceContext,
)


class SyncServiceHost(IServiceHost):
    """A service host that runs all commands and event handlers synchronously.

    This should be used carefully, as the handlers registered here will be
    invoked by and on other threads. Handlers *must* be threadsafe. This host
    is most useful for testing or for services that manage their own threads.
    """

    def __init__(self):
        super().__init__()
        self.registry = HandlerRegistry()
        self._executor = HandlerRegistryExecutor(self.registry, _execute_sync)

    @override
    def start(self):
        return True

    @override
    def stop(self):
        return True

    @property
    @override
    def is_running(self):
        return True

    @property
    @override
    def is_stopped(self):
        return False

    @property
    @override
    def has_error(self):
        return None

    @override
    def handle_event(self, name: str, *args, **kwargs):
        return self._executor.handle_event(name, *args, **kwargs)

    @override
    def handle_command(self, name, *args, **kwargs):
        return self._executor.handle_command(name, *args, **kwargs)

    @override
    def list_commands(self):
        return self.registry.list_command_handlers()


def _execute_sync(handler, *args, **kwargs) -> Promise:
    _, call = Promise.from_callable(handler, *args, **kwargs)
    return call()


def create_sync_service(fura: Fura, name: str) -> IServiceContext:
    service = SyncServiceHost()
    fura.add_service(service)

    return SimpleServiceContext(
        name=name,
        listen=service.registry.add_event_handler,
        register_command=service.registry.add_command_handler,
        fire_event=fura.fire_event,
        execute_command=fura.execute_command,
    )
