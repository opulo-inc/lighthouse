# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from __future__ import annotations

from typing import override

from glimmer.common.threading.promise import Promise

from .core import HandlerRegistry, run_command_handler_with_executor, run_event_handlers_with_executor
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
        handlers = self.registry.get_event_handlers(name)

        return run_event_handlers_with_executor(
            event_name=name, event_args=args, event_kwargs=kwargs, handlers=handlers, executor=_execute_sync
        )

    @override
    def handle_command(self, name, *args, **kwargs):
        handler = self.registry.get_command_handler(name)
        return run_command_handler_with_executor(
            command_name=name, command_args=args, command_kwargs=kwargs, handler=handler, executor=_execute_sync
        )

    @override
    def list_commands(self):
        return self.registry.list_command_handlers()


def _execute_sync(handler, *args, **kwargs) -> Promise:
    p = Promise()
    try:
        p.resolve(handler(*args, **kwargs))
    except BaseException as err:  # noqa: BLE001
        p.reject(err)
    return p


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
