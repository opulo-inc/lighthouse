# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import functools
import inspect
import queue
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from contextvars import ContextVar
from typing import Any, cast, override

from glimmer.common.contextvars import use_contextvars

from .looping import LoopingThread
from .promise import Promise

"""
Deferred (asynchronous) call executor.

That sort description isn't all that helpful on its own, so it's useful to take
a deeper look: The classes here are intended to allow *deferring* the execution
of a function- that is, stashing away the function and its arguments to be
called at some point in the future. Typically, deferred calls (*deferreds*) are
called *concurrently* in a separate thread, which makes them especially useful
for long-running or *blocking* functions. Deferring a function returns a Promise
which can be used to get the result of the call once its done. For example:

    count_promise = defer(count_all_humans_one_by_one, on="earth")
    # do other stuff
    count = count_promise.result()

On a practical level, deferring a call adds the call to some *queue* that a
*dispatcher* is watching. The dispatcher works through the queue of calls,
executes them, and stores the results on the associated promise. The dispatcher
typically, though not strictly, runs in a separate thread.

In many ways this is all similar to existing concepts in Python: the Dispatcher
looks a lot like an asyncio EventLoop, Promises look a lot like Futures and
Twisted's Deferred. The difference here is in the relative simplicity and
agnostic nature of this implementation: this is really only concerned with
*control flow*, not making everything non-blocking. In fact, it's totally fine
to use this in a blocking fashion!

Another critical difference between this implementation and similar ones is that
in most cases, concurrency libraries are extremely tuned for throughput and
high concurrency. For example, concurrent.futures.Executor has a "fan-out"
approach where it schedules a set of tasks onto a pool of ephemeral workers,
and the tasks can be completed by any worker in any order. This is basically
the opposite - a dispatcher is intended to be associated with a single,
long-lived thread and calls are expected to be completed one at time.

See:
- https://docs.twisted.org/en/twisted-18.9.0/core/howto/defer-intro.html
- https://github.com/klahnakoski/mo-threads/blob/dev/mo_threads/signals.py
"""


class AbstractDispatcher(ABC):
    """Abstract base for all Dispatchers"""

    @abstractmethod
    def defer[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        """Queues the function to be called sometime in the future and returns
        a Promise."""
        raise NotImplementedError()

    @abstractmethod
    def dispatch_one(self):
        """Dequeue and dispatch one deferred call. Typically called by a worker
        thread in a loop."""
        raise NotImplementedError()

    @abstractmethod
    def is_empty(self) -> bool:
        """Returns True if there is no outstanding calls to dispatch."""
        raise NotImplementedError()

    def wrap[**P, R](self, target: Callable[P, R]) -> "DeferredFnWrapper[P, R]":
        """Wraps the given function so that whenever its called, the call
        will get deferred to this dispatcher."""
        wrapper = DeferredFnWrapper(self, target)
        wrapper = functools.update_wrapper(wrapper=wrapper, wrapped=target)
        return cast(DeferredFnWrapper[P, R], wrapper)

    def proxy[T](self, target: T) -> T:
        """Wraps the given object so that any instance methods are deferred."""
        proxy = DeferredObjectProxy(target, self)
        return cast(T, proxy)


_current_dispatcher = ContextVar[Any]("_current_dispatcher", default=None)


class SequentialDispatcher(AbstractDispatcher):
    """A dispatcher that ensures deferred calls are made sequentially.

    This is essentially a *demultiplexer*. It's useful for things like managing
    communication with a serial port, where only one operation can be happening
    at a time and the order of operations is important.
    """

    __slots__ = ("_queue",)

    def __init__(self):
        super().__init__()
        self._queue = queue.SimpleQueue()

    @override
    def is_empty(self):
        return self._queue.empty()

    @override
    def dispatch_one(self):
        try:
            call = self._queue.get(block=True, timeout=1)
            with use_contextvars({_current_dispatcher: self}):
                call()
        except queue.Empty:
            return

    @override
    def defer[**P, R](self, fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
        call = _DeferredCall(fn, fn_args, fn_kwargs)
        promise = call.promise

        # If defer() is called from within the same thread that's currently executing a deferred call,
        # result() will deadlock. In that case, the call is immediately invoked instead of being deferred.
        if _current_dispatcher.get() is self:
            call()
        else:
            self._queue.put(call)

        return promise


class _DeferredCall:
    __slots__ = ("fn", "fn_args", "fn_kwargs", "promise")

    def __init__(self, fn: Callable[..., Any], fn_args, fn_kwargs):
        super().__init__()
        self.fn: Callable[..., Any] = fn
        self.fn_args: Sequence[Any] = fn_args
        self.fn_kwargs: Mapping[str, Any] = fn_kwargs
        self.promise: Promise = Promise()

    def __call__(self):
        try:
            result = self.fn(*self.fn_args, **self.fn_kwargs)
            self.promise.resolve(result)
        except Exception as e:  # noqa: BLE001
            self.promise.reject(e)

        # Release all references
        self.fn = None  # type: ignore
        self.fn_args = None  # type: ignore
        self.fn_kwargs = None  # type: ignore
        self.promise = None  # type: ignore


def create_dispatcher_thread(dispatcher: AbstractDispatcher, *, name: str):
    """Convenience method to make a simple WorkerThread for a given Dispatcher."""
    thread = LoopingThread(
        dispatcher.dispatch_one,
        name=name,
    )

    # When the thread is stopped, queue a dummy call to wake up the thread if it's waiting on queue.get() and allow it
    # to exit faster.
    def wakeup():
        pass

    def on_settled(p: Promise):
        if p.cancelled:
            _ = dispatcher.defer(wakeup)

    thread.promise.add_settled_callback(on_settled)

    return thread


class DeferredFnWrapper[**P, R]:
    """A function wrapper that defers all calls.

    Simply calling a wrapped function should be identical to calling the
    unwrapped function, it's just that the actual execution will be sent to a
    dispatcher, that is:

        result = normal_fn()
        result = wrapped_fn()
        assert result == result

    This is because __call__() immediately fetches the result of the Promise
    returned by the dispatcher. The really useful bit is that this adds a
    special .promise() method to the wrapped function:

        promise = wrapped_fn.promise()
        # do other stuff
        result = promise.result()

    The cherry on top is that promises can also be awaited, so this
    interoperates nicely with asyncio:

        result = await wrapped_fn.promise()
    """

    __name__: str  # pyright: ignore[reportUninitializedInstanceVariable]

    def __init__(self, dispatcher: AbstractDispatcher, target: Callable[P, R]):
        super().__init__()
        self.__dispatcher__ = dispatcher
        self.__wrapped__ = target

        for attr in functools.WRAPPER_ASSIGNMENTS:
            try:
                value = getattr(target, attr)
            except AttributeError:
                pass
            else:
                setattr(self, attr, value)

    def promise(self, *args: P.args, **kwargs: P.kwargs) -> Promise[R]:
        return self.__dispatcher__.defer(self.__wrapped__, *args, **kwargs)

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> R:
        return self.promise(*args, **kwargs).result()


class DeferredObjectProxy:
    """An object proxy that wraps an object so that all methods are deferred."""

    __slots__ = ("__wrapped__", "__dispatcher__", "__fn_wrappers__")

    def __init__(self, target: Any, dispatcher: AbstractDispatcher):
        super().__init__()
        self.__wrapped__ = target
        self.__dispatcher__ = dispatcher

        wrappers = {}
        for k, fn in inspect.getmembers(target, inspect.ismethod):
            if k.startswith("_"):
                continue

            wrappers[k] = dispatcher.wrap(fn)

        self.__fn_wrappers__ = wrappers

    def unwrap(self) -> Any:
        return self.__wrapped__

    @override
    def __dir__(self):
        return dir(self.__wrapped__)

    @override
    def __str__(self):
        return str(self.__wrapped__)

    @override
    def __repr__(self):
        return f"<{type(self).__name__} at 0x{id(self):x} for {type(self.__wrapped__).__name__} at 0x{id(self.__wrapped__):x}>"

    @override
    def __setattr__(self, name: str, value: Any):
        if name in DeferredObjectProxy.__slots__:
            object.__setattr__(self, name, value)
        else:
            setattr(self.__wrapped__, name, value)

    def __getattr__(self, name) -> DeferredFnWrapper | Callable[..., Any] | Any:
        fn = self.__fn_wrappers__.get(name)

        if fn is not None:
            return fn

        return getattr(self.__wrapped__, name)

    @override
    def __delattr__(self, name: str) -> None:
        if name in DeferredObjectProxy.__slots__:
            object.__delattr__(self, name)
        else:
            delattr(self.__wrapped__, name)


def promise_for[**P, R](fn: Callable[P, R], *fn_args: P.args, **fn_kwargs: P.kwargs) -> Promise[R]:
    """A type helper for getting a promise for a deferred, proxied functions or method.

    Instead of proxied.fn(...), you can use promise_for(fn, ...) and get nice
    type checking.
    """
    if not isinstance(fn, DeferredFnWrapper):
        msg = f"{fn} is not a DeferredFnWrapper"
        raise TypeError(msg)

    return fn.promise(*fn_args, **fn_kwargs)
