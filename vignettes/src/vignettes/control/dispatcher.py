# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import functools
import queue
from collections.abc import Callable
from typing import Any

from .promise import Promise


class CallQueueDispatcher:
    def __init__(self):
        self._queue = queue.SimpleQueue()

    def dispatch(self):
        try:
            call = self._queue.get(block=True, timeout=1.0)
            call()
        except queue.Empty:
            return

    def queue(self, fn, *fn_args, **fn_kwargs):
        call = _QueuedCall(fn, fn_args, fn_kwargs)
        self._queue.put(call)
        return call.promise

    def wrap(self, target: Callable[..., Any]) -> Callable[..., Any]:
        wrapper = _CallQueueProxyFnWrapper(self, target)
        wrapper = functools.update_wrapper(wrapper=wrapper, wrapped=target)
        return wrapper


class _QueuedCall:
    def __init__(self, fn, fn_args, fn_kwargs):
        self.fn = fn
        self.fn_args = fn_args
        self.fn_kwargs = fn_kwargs
        self.promise = Promise()

    def __call__(self):
        try:
            result = self.fn(*self.fn_args, **self.fn_kwargs)
            self.promise.resolve(result)
        except Exception as e:  # noqa: BLE001
            self.promise.reject(e)


class _CallQueueProxyFnWrapper:
    def __init__(self, dispatcher, target):
        self.dispatcher = dispatcher
        self.target = target

    def promise(self, *args, **kwargs):
        return self.dispatcher.queue(self.target, *args, **kwargs)

    def __call__(self, *args, **kwargs):
        return self.promise(*args, **kwargs).result()


class CallQueueObjectProxy:
    def __init__(self, target: Any, dispatcher: CallQueueDispatcher):
        self.target = target
        self.dispatcher = dispatcher

    def __getattr__(self, name: str) -> _CallQueueProxyFnWrapper | Callable[..., Any] | Any:
        fn = getattr(self.target, name)

        if not callable(fn):
            return fn

        return self.dispatcher.wrap(fn)
