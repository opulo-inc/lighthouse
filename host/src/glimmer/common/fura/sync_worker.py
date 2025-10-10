# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from __future__ import annotations

from collections.abc import Callable
from typing import override

from glimmer.common.threading.promise import Promise

from .core import HandlerRegistry, HandlerRegistryExecutor
from .fura import Fura
from .types import (
    IWorker,
    IWorkerContext,
    SimpleWorkerContext,
)


class SyncWorker(IWorker):
    """A worker that runs all commands and event handlers synchronously.

    This should be used carefully, as the handlers registered here will be
    invoked by and on other threads. Handlers *must* be threadsafe. This worker
    is most useful for testing or for workers that manage their own threads.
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

    @override
    def call_soon[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        return _execute_sync(fn, *fn_args, **fn_kwargs)

    @override
    def call_later[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        raise NotImplementedError


def _execute_sync(handler, *args, **kwargs) -> Promise:
    return Promise.from_callable(handler, *args, **kwargs)


def create_sync_worker(fura: Fura, name: str) -> IWorkerContext:
    worker = SyncWorker()
    fura.add_worker(worker)

    return SimpleWorkerContext(
        name=name,
        listen=worker.registry.add_event_handler,
        register_command=worker.registry.add_command_handler,
        fire_event=fura.fire_event,
        execute_command=fura.execute_command,
        call_soon=worker.call_soon,
        call_later=worker.call_later,
    )
