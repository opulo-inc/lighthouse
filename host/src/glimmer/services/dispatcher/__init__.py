# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from typing import cast, override

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.subsystem import AbstractSubsystem
from glimmer.common.threading.deferred import DeferredObjectProxy, SequentialDispatcher, create_dispatcher_thread
from glimmer.common.threading.looping import LoopingThread
from glimmer.common.threading.promise import Promise

log = logging.bind(prefix="dispatcher")


class DispatcherSubsystem(AbstractSubsystem):
    _dispatcher: SequentialDispatcher
    _thread: LoopingThread

    def __init__(self):
        super().__init__()
        self._dispatcher = SequentialDispatcher()
        self._thread = create_dispatcher_thread(self._dispatcher, name="dispatcher")

    @property
    def dispatcher(self):
        return self._dispatcher

    def defer[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        return self._dispatcher.defer(fn, *fn_args, **fn_kwargs)

    def proxy[T](self, target: T) -> T:
        return cast(T, DeferredObjectProxy(target, self._dispatcher))

    @override
    def setup(self):
        pass

    @override
    def start(self):
        self._thread.start()
        _ = self._dispatcher.defer(self._on_start)

    def _on_start(self):
        log.info("thread started")

    @override
    def stop(self):
        self._thread.stop()

    @property
    @override
    def started(self):
        return self._thread.is_alive

    @property
    @override
    def stopped(self):
        return self._thread.stopped

    @property
    @override
    def error(self):
        return self._thread.promise.error


def defer[**P, R](fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
    dispatcher = REGISTRY.get(DispatcherSubsystem)
    return dispatcher.defer(fn, *fn_args, **fn_kwargs)


def setup_subsystem(context):
    subsystem = DispatcherSubsystem()

    context.register_subsystem(DispatcherSubsystem, subsystem)
    context.on_start.connect(lambda *_: subsystem.start(), weak=False)
    context.on_stop.connect(lambda *_: subsystem.stop(), weak=False)

    return subsystem
