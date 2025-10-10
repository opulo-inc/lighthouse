# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import override

from glimmer.common.threading.deferred import SequentialDispatcher, create_dispatcher_thread
from glimmer.common.threading.looping import LoopingThread
from glimmer.common.threading.promise import Promise

from .core import HandlerRegistry, HandlerRegistryExecutor
from .fura import Fura
from .types import (
    IWorker,
    IWorkerContext,
    SimpleWorkerContext,
)


@dataclass(kw_only=True, slots=True)
class ThreadWorker(IWorker):
    """A worker that runs within a separate thread."""

    name: str

    dispatcher: SequentialDispatcher = field(default_factory=SequentialDispatcher, init=False, repr=False)
    thread: LoopingThread = field(init=False, repr=False)
    registry: HandlerRegistry = field(default_factory=HandlerRegistry, init=False, repr=False)
    executor: HandlerRegistryExecutor = field(init=False, repr=False)

    def __post_init__(self):
        self.thread = create_dispatcher_thread(self.dispatcher, name=self.name)
        self.executor = HandlerRegistryExecutor(self.registry, self.dispatcher.defer)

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
        self.executor.handle_event(name, *args, **kwargs)

    @override
    def handle_command(self, name, *args, **kwargs):
        return self.executor.handle_command(name, *args, **kwargs)

    @override
    def list_commands(self):
        return self.registry.list_command_handlers()

    @override
    def call_soon[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        p = self.dispatcher.defer(fn, *fn_args, **fn_kwargs)
        p.trace_unhandled_rejection()
        return p

    @override
    def call_later[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        p = self.dispatcher.defer_lazy(fn, *fn_args, **fn_kwargs)
        p.trace_unhandled_rejection()
        return p


def create_thread_worker(fura: Fura, name: str) -> IWorkerContext:
    # TODO: If this is done after start() is called, then the worker's thread is never started. Should we warn/error/support
    # that?
    worker = ThreadWorker(name=name)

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
