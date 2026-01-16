# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import sys
import threading
import traceback
from collections.abc import Callable, Iterable, Mapping
from dataclasses import InitVar, dataclass, field
from functools import partial
from types import FrameType, MappingProxyType
from typing import Any, override
from warnings import warn

from glimmer.common import logging

from .promise import InvalidStateError, Promise

_active_threads: dict[int, "BaseThread"] = {}


@dataclass()
class BaseThread:
    """A wrapper over threading.Thread with helpful behaviors:

    - Result & exception tracking via Promise
    - start() and stop()
    - with statement support
    """

    fn: InitVar[Callable]
    args: InitVar[tuple[Any, ...]] = ()
    kwargs: InitVar[Mapping[str, Any] | None] = None
    name_: InitVar[str | None] = None
    daemon: InitVar[bool] = False

    promise: Promise = field(init=False, default_factory=Promise)
    log: logging.Logger = field(init=False, repr=False)

    _fn: Callable = field(init=False)
    _args: Iterable[Any] = field(init=False)
    _kwargs: Mapping[str, Any] = field(init=False)
    _thread: threading.Thread = field(init=False)
    _start_called: bool = field(init=False, default=False, repr=False)

    def __post_init__(self, fn, args, kwargs, name_, daemon):
        self._fn = fn
        self._args = args
        self._kwargs = kwargs or {}

        if name_ is None:
            name_ = _get_callable_name(self._fn)

        self.log = logging.prefix(f"thread:{name_}")

        self._thread = threading.Thread(
            target=self.__bootstrap,
            name=name_,
            daemon=daemon,
        )

    def __del__(self):
        # TODO: Check for unhandled promise rejection
        self.promise = None  # type: ignore
        self._thread = None  # type: ignore

    @property
    def name(self) -> str:
        return self._thread.name

    @name.setter
    def name(self, val: str):
        self._thread.name = val

    @property
    def daemonic(self) -> bool:
        return self._thread.daemon

    @property
    def id(self) -> int | None:
        return self._thread.ident

    @property
    def is_alive(self) -> bool:
        return self._thread.is_alive()

    @property
    def is_current_thread(self) -> bool:
        return threading.current_thread() == self._thread

    @property
    def was_started(self) -> bool:
        return self._start_called

    @property
    def stopped(self) -> bool:
        return self.promise.settled

    def __bootstrap(self):
        ident = self._thread.ident
        assert ident is not None

        _active_threads[ident] = self

        self.log.debug("bootstrapped, invoking main")

        try:
            self._main()

        finally:
            del _active_threads[ident]
            self.log.debug("terminating")

    def _main(self):
        if self.promise.cancelled:
            self.log.debug("cancelled before main() invoked, exiting")
            return

        try:
            result = self._fn(*self._args, **self._kwargs)
            self.log.success("work done, resolving promise")

            if self.promise.cancelled:
                self.log.debug("promise was cancelled before resolution")
                return

            self.promise.resolve(result)

        except InvalidStateError:
            self.log.warn("promise settled outside of thread flow")
            pass

        except BaseException as exc:  # noqa: BLE001
            self.log.warn("work failed, rejecting promise", err=exc)
            self.promise.reject(exc)

        finally:
            # Avoid a refcycle if the thread is running a function with
            # an argument that has a member that points to the thread.
            del self._fn, self._args, self._kwargs

    def start(self):
        if self._start_called:
            msg = "Thread can only be started once"
            raise RuntimeError(msg)
        self._start_called = True
        self._thread.start()
        self.log.success("thread started")

    def stop(self, timeout: float | None = None):
        """Stop the thread.

        If the thread's promise is not already resolved, it'll be cancelled.

        Note that this base class does not inherently handle signalling the
        thread itself to stop, since that is going to be implementation-specific
        (for example, a simple loop thread might use an Event, whereas a Queue
        worker thread might use a "None" entry).
        """
        self.log.debug("stop() called, cancelling promise")
        _ = self.promise.cancel()

        if self.is_current_thread:
            self.log.debug("stop() called within thread, returning")
            return

        if not self.is_alive:
            self.log.debug("stop() called while dead, returning")
            return

        self.log.debug("joining", timeout=timeout)
        self._thread.join(timeout=timeout)

        if self._thread.is_alive():
            frame = self._current_frame()
            stack = "".join(traceback.format_stack(frame, limit=4))

            msg = f"{self} did not stop cleanly, waited {timeout} seconds.\n: Stack:\n\n{stack}"
            raise TimeoutError(msg)

        self.log.success("stopped")

    def _current_frame(self) -> FrameType | None:
        for thread_id, frame in sys._current_frames().items():  # type: ignore[reportPrivateUsage]
            if thread_id == self._thread.ident:
                return frame
        return None

    def __check_started(self):
        if not self._start_called:
            msg = "Thread.result() will deadlock when Thread.start() has not been called"
            raise RuntimeError(msg)

    def result(self, timeout: float | None = None):
        self.__check_started()
        return self.promise.result(timeout=timeout)

    async def __await__(self):
        self.__check_started()
        return await self.promise

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, ttype, value, tb):
        self.stop()
        return ttype is None

    @override
    def __repr__(self):
        cls_name = self.__class__.__name__
        thread_name = self.name
        thread_id = self.id
        daemon = self._thread.daemon

        status = "not started"
        if self._start_called:
            status = "starting"
        if self._start_called and self.is_alive:
            status = "running"
        if self._start_called and not self.is_alive:
            status = "stopped"

        return (
            f"<{cls_name} name={thread_name} id={thread_id} daemon={daemon} status={status} promise={self.promise!r}>"
        )


def active_threads() -> MappingProxyType[int, BaseThread]:
    """Returns the set of currently active managed threads.

    Does not include threads that have never been started, have been stopped,
    or threads created directly using builtin threading.Thread().

    Always returns a copy, not the live value, so it is safe to treat this
    as immutable.
    """
    return MappingProxyType({} | _active_threads)


def _get_callable_name(fn: Callable | partial) -> str:
    match fn:
        case partial():
            return _get_callable_name(fn.func)
        case Callable() if hasattr(fn, "__qualname__"):
            return fn.__qualname__
        case Callable() if hasattr(fn, "__name__"):
            return fn.__name__
        case Callable() if hasattr(fn, "__class__"):
            return fn.__class__.__name__
        case _:
            warn(f"could not determine name for thread target function {type(fn)!r}", stacklevel=2)
            return "unknown"
