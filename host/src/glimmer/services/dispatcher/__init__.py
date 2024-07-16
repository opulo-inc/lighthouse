# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from typing import cast

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.threading.deferred import DeferredObjectProxy, SequentialDispatcher, create_dispatcher_thread
from glimmer.common.threading.looping import LoopingThread
from glimmer.common.threading.promise import Promise

log = logging.bind(prefix="dispatcher")


class DispatcherSubsystem:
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

    def start(self):
        self._thread.start()

        # Run this on the dispatcher's thread, since it'll confirm that the thread is working as expected and allow
        # allow loglady to output a nice thread identifier for it, both of which are helpful when debugging.
        def _on_start():
            log.debug("thread started")

        _ = self._dispatcher.defer(_on_start)

        return self._thread

    def stop(self):
        self._thread.stop()


def defer[**P, R](fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
    dispatcher = REGISTRY.get(DispatcherSubsystem)
    return dispatcher.defer(fn, *fn_args, **fn_kwargs)


def setup_subsystem(context):
    subsystem = DispatcherSubsystem()

    context.register_subsystem(DispatcherSubsystem, subsystem)

    def handle_start(*_):
        thread = subsystem.start()
        context.register_thread(thread)

    context.on_start.connect(handle_start, weak=False)
    context.on_stop.connect(lambda *_: subsystem.stop(), weak=False)

    return subsystem
