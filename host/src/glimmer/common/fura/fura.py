# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from types import MappingProxyType

from glimmer.common.threading.promise import Promise

from .core import apply_command_middlewares, apply_event_middlewares
from .errors import CommandNotFoundError, ServiceStartError, ServiceStopError
from .types import (
    ICommandMiddleware,
    IEventMiddleware,
    IServiceHost,
)


class Fura:
    def __init__(self):
        super().__init__()
        self._services: set[IServiceHost] = set()
        self._event_middleware: list[IEventMiddleware] = []
        self._command_middleware: list[ICommandMiddleware] = []

    def add_service(self, service: IServiceHost):
        self._services.add(service)

    def start(self):
        for service in self._services:
            if not service.start():
                raise ServiceStartError(service)

    def stop(self):
        for service in self._services:
            if not service.stop():
                raise ServiceStopError(service)

    def check_for_errors(self):
        for service in self._services:
            if service.has_error:
                return service.has_error
        return None

    def add_event_middleware(self, middleware: IEventMiddleware):
        self._event_middleware.append(middleware)

    def add_command_middleware(self, middleware: ICommandMiddleware):
        self._command_middleware.append(middleware)

    def fire_event(self, name, *args, **kwargs):
        result = apply_event_middlewares(self._event_middleware, name, args, kwargs)

        if result is None:
            return

        self._deliver_event_to_services(*result)

    def _deliver_event_to_services(self, name, args, kwargs):
        for service in self._services:
            _ = service.handle_event(name, *args, **kwargs)

    def execute_command(self, name, *args, **kwargs) -> Promise:
        result = apply_command_middlewares(self._command_middleware, name, args, kwargs)

        if isinstance(result, Promise):
            return result

        return self._execute_command_via_services(name, args, kwargs)

    def _execute_command_via_services(self, name, args, kwargs) -> Promise:
        for service in self._services:
            promise = service.handle_command(name, *args, **kwargs)
            if promise is not None:
                promise.trace_unhandled_rejection()
                return promise

        promise = Promise()
        promise.reject(CommandNotFoundError(name))
        return promise

    def registered_commands(self):
        commands = {}

        for service in self._services:
            commands = commands | service.list_commands()

        return MappingProxyType(commands)
