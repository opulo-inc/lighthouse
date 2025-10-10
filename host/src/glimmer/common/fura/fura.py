# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from types import MappingProxyType

from glimmer.common.threading.promise import Promise

from .core import apply_command_middlewares, apply_event_middlewares
from .errors import CommandNotFoundError, WorkerStartError, WorkerStopError
from .types import (
    CommandHandler,
    ICommandMiddleware,
    IEventMiddleware,
    IWorker,
)


class Fura:
    def __init__(self):
        super().__init__()
        self._workers: list[IWorker] = list()
        self._event_middleware: list[IEventMiddleware] = []
        self._command_middleware: list[ICommandMiddleware] = []

    def add_worker(self, worker: IWorker):
        self._workers.append(worker)

    def start(self):
        for worker in self._workers:
            if not worker.start():
                raise WorkerStartError(worker)

    def stop(self):
        for worker in self._workers:
            if not worker.stop():
                raise WorkerStopError(worker)

    def check_for_errors(self) -> Exception | None:
        for worker in self._workers:
            if worker.has_error:
                return worker.has_error
        return None

    def add_event_middleware(self, middleware: IEventMiddleware):
        self._event_middleware.append(middleware)

    def add_command_middleware(self, middleware: ICommandMiddleware):
        self._command_middleware.append(middleware)

    def fire_event(self, name, *args, **kwargs):
        middleware_result = apply_event_middlewares(self._event_middleware, name, args, kwargs)

        if middleware_result is None:
            return

        for worker in self._workers:
            _ = worker.handle_event(name, *args, **kwargs)

    def execute_command(self, name, *args, **kwargs) -> Promise:
        middleware_result = apply_command_middlewares(self._command_middleware, name, args, kwargs)

        if isinstance(middleware_result, Promise):
            return middleware_result

        for worker in self._workers:
            promise = worker.handle_command(name, *args, **kwargs)
            if promise is not None:
                promise.trace_unhandled_rejection()
                return promise

        promise = Promise()
        promise.reject(CommandNotFoundError(name))
        return promise

    def registered_commands(self) -> MappingProxyType[str, CommandHandler]:
        commands = {}

        for worker in self._workers:
            commands = commands | worker.list_commands()

        return MappingProxyType(commands)
