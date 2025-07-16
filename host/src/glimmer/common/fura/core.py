# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from types import MappingProxyType
from typing import override

from glimmer.common import logging
from glimmer.common.threading.promise import Promise

from .types import (
    CommandHandler,
    EventHandler,
    HandlerArgs,
    HandlerExecutor,
    HandlerKWArgs,
    HandlerTuple,
    ICommandMiddleware,
    IEventMiddleware,
    IHandlerRegistry,
)


def logger():
    return logging.bind(prefix="fura")


def apply_event_middlewares(
    middlewares: list[IEventMiddleware], name: str, args: HandlerArgs, kwargs: HandlerKWArgs
) -> HandlerTuple | None:
    for middleware in middlewares:
        result = middleware(name, args, kwargs)
        if result is None:
            return None
        name, args, kwargs = result
    return name, args, kwargs


def apply_command_middlewares(
    middlewares: list[ICommandMiddleware], name: str, args: HandlerArgs, kwargs: HandlerKWArgs
) -> HandlerTuple | Promise:
    for middleware in middlewares:
        result = middleware(name, args, kwargs)
        if isinstance(result, Promise):
            return result
        name, args, kwargs = result
    return name, args, kwargs


class HandlerRegistry(IHandlerRegistry):
    def __init__(self):
        super().__init__()
        self._event_handlers: dict[str, set[EventHandler]] = {}
        self._command_handlers: dict[str, CommandHandler] = {}

    @override
    def add_event_handler(self, name: str, handler: EventHandler):
        handlers = self._event_handlers.setdefault(name, set())
        handlers.add(handler)

    @override
    def get_event_handlers(self, name: str):
        handlers = self._event_handlers.get(name, None)
        if handlers is None:
            return None
        return frozenset(handlers)

    @override
    def add_command_handler(self, name: str, handler: CommandHandler):
        if name in self._command_handlers:
            msg = f"Handler for command '{name}' already registered."
            raise KeyError(msg)
        self._command_handlers[name] = handler

    @override
    def get_command_handler(self, name: str) -> CommandHandler | None:
        return self._command_handlers.get(name, None)

    @override
    def list_command_handlers(self):
        return MappingProxyType(self._command_handlers)


class HandlerRegistryExecutor:
    def __init__(self, registry, executor):
        super().__init__()
        self.registry = registry
        self.executor = executor

    def handle_event(self, name: str, *args, **kwargs) -> Promise | None:
        handlers = self.registry.get_event_handlers(name)
        return run_event_handlers_with_executor(
            event_name=name, event_args=args, event_kwargs=kwargs, handlers=handlers, executor=self.executor
        )

    def handle_command(self, name: str, *args, **kwargs) -> Promise | None:
        handler = self.registry.get_command_handler(name)
        return run_command_handler_with_executor(
            command_name=name, command_args=args, command_kwargs=kwargs, handler=handler, executor=self.executor
        )


def run_event_handlers_with_executor(
    *,
    event_name: str,
    event_args,
    event_kwargs,
    executor: HandlerExecutor,
    handlers: Iterable[EventHandler] | None,
) -> Promise | None:
    if not handlers:
        return None

    promises = []

    for handler in handlers:
        promise = executor(handler, *event_args, **event_kwargs)
        promises.append(promise)

    all_promises = Promise.all(*promises)
    # TODO: This provides *some* feedback when event handlers error, but should we do more?
    all_promises.trace_unhandled_rejection()

    return all_promises


def run_command_handler_with_executor(
    *, command_name: str, command_args, command_kwargs, handler: CommandHandler | None, executor: HandlerExecutor
) -> Promise | None:
    if handler is None:
        return None

    promise = executor(handler, *command_args, **command_kwargs)
    promise.trace_unhandled_rejection()
    return promise
