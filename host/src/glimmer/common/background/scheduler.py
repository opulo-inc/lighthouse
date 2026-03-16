# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Helpers for running background tasks via a simple thread pool executor.

Mostly a simple thread-based version of https://aiojobs.readthedocs.io/en/stable/index.html#, and serves as a wrapper
over `concurrent.futures.ThreadPoolExecutor`.
"""

from __future__ import annotations

import asyncio
import contextvars
import functools
import threading
from collections.abc import Awaitable, Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Final, cast, override
from warnings import warn

from glimmer.common import lifespan, logging

from .exceptions import CancelledError, ExceptionContext, ExceptionHandler, InvalidStateError, default_exception_handler


@dataclass(kw_only=True, slots=True)
class Scheduler(lifespan.SupportsLifespan):
    """A background task scheduler, which can be used to run tasks in the background (on another thread) with limited
    concurrency.

    Some care has to be taken when dealing with exceptions raised by background jobs. If a job's `func` raises an
    exception, the scheduler's exception handler will be invoked with an `ExceptionContext` [^1]. By default, this
    will result in the exception being logged. This may or may not be desirable or sufficient for the intended use case.

    For the case of "fire-and-forget" background tasks, where no code directly observes the result of the task, the
    default behavior of "log-and-continue" is likely fine. Examples include things like pushing logs to a remote server,
    sending analytics data, or other non-critical background tasks where failure is not a big deal.

    For the case of using a scheduler for *concurrency*, where the main point is to run multiple tasks in parallel
    and gather their results, the default behavior is actually going to cause unnecessary noise as exceptions will be
    logged as well as being raised when the job's result is fetched. In this case, it's probably best to use an exception
    handler that doesn't log anything. `noop_exception_handler` is provided for this purpose.

    In other cases, it's probably more useful to wrap jobs in a way that exceptions are handled or collected within the
    job itself, rather than relying on the scheduler's exception handler.

    [^1]: Unlike `aiojobs`, the exception handler will be invoked even if the job is "observed" (`wait()`ed or
          `await`ed). This is because there isn't a reliable way to track observation, as with pre-emptive
          multithreading it's entirely possible for a job to complete before `spawn()` returns and caller even has a
          chance to observe it.
    """

    name: str = "default"
    concurrency: int = 1
    shutdown_timeout: float | None = field(default=None, repr=False)
    exception_handler: ExceptionHandler = field(default=default_exception_handler, repr=False)
    log: logging.Logger = field(init=False, repr=False)

    _executor: ThreadPoolExecutor | None = field(init=False, repr=False, default=None)
    _pending: set[Future] = field(init=False, repr=False, default_factory=set)
    _is_closed: bool = field(init=False, repr=False, default=False)

    def __post_init__(self):
        self.log = logging.named(f"background.scheduler:{self.name}")

    @property
    def pending_count(self):
        """Return the number of pending jobs, this might be incorrect since it does not lock the internal set."""
        return len(self._pending)

    def _check_valid(self):
        if self._is_closed:
            msg = "attempted spawn() on closed scheduler"
            raise InvalidStateError(msg)

        if not (executor := self._executor):
            msg = "attempted spawn() on scheduler before startup"
            raise InvalidStateError(msg)

        return executor

    def spawn[**P, R](self, func: Callable[P, R], /, *args: P.args, **kwargs: P.kwargs) -> Job[R]:
        """Spawn schedules a job to run in the background."""
        executor = self._check_valid()

        ctx = contextvars.copy_context()
        ctx_call = functools.partial(ctx.run, func, *args, **kwargs)

        future = executor.submit(ctx_call)

        self._pending.add(future)
        future.add_done_callback(self._pending.remove)

        job = Job(
            func=func,
            _scheduler=self,
            _future=cast(Future[R], future),
        )

        return job

    def wrap[**P, R](self, func: Callable[P, R]) -> Callable[P, Awaitable[R]]:
        """A decorator or function wrapper that wraps the function with `spawn()`."""

        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            return await self.spawn(func, *args, **kwargs)

        return wrapper

    @override
    def lifespan(self):
        self._startup()
        try:
            yield self
        finally:
            self._shutdown()

    def _startup(self):
        if self._executor is not None:
            msg = "attempted startup() on already started scheduler"
            raise RuntimeError(msg)

        self._executor = ThreadPoolExecutor(
            max_workers=self.concurrency,
            thread_name_prefix=f"bg-{self.name}",
        )

    def _shutdown(self):
        # Like asyncio, run the actual shutdown in another thread since Executor.shutdown() doesn't accept a timeout
        # argument.
        if not self._executor:
            return True

        self._is_closed = True

        self.log.info(
            "shutting down executor...",
            timeout=self.shutdown_timeout,
            pending_jobs=len(self._pending),
        )

        thread = threading.Thread(target=self._do_shutdown)
        thread.start()
        thread.join(timeout=self.shutdown_timeout)

        if thread.is_alive():
            self.log.warn(
                "executor did not shutdown in time",
                timeout=self.shutdown_timeout,
                pending_jobs=len(self._pending),
            )
            return False

        self.log.success("executor shutdown cleanly")

        return True

    def _do_shutdown(self):
        if not self._executor:
            return
        self._executor.shutdown(wait=True)


@dataclass(kw_only=True, slots=True)
class Job[R = Any]:
    func: Final[Callable]

    _future: Final[Future[R]] = field(repr=False)
    _scheduler: Scheduler = field(repr=False)

    _was_cancelled: bool = field(init=False, repr=False, default=False)

    def __post_init__(self):
        self._future.add_done_callback(self._handle_future_done)

    def wait(self, timeout: float | None) -> R:
        return self._future.result(timeout=timeout)

    def cancel(self) -> bool:
        self._was_cancelled = True
        return self._future.cancel()

    def __await__(self):
        return asyncio.futures.wrap_future(self._future).__await__()

    def _handle_future_done(self, future):
        scheduler = self._scheduler
        # Don't keep a reference to the scheduler after completion.
        del self._scheduler

        match future.exception():
            case None:
                return
            case CancelledError() if self._was_cancelled:
                return
            case _ as err:
                try:
                    scheduler.exception_handler(
                        ExceptionContext(
                            scheduler=scheduler,
                            job=self,
                            exception=err,
                        ),
                    )
                except Exception as err:  # noqa: BLE001
                    warn(f"exception handler unexpectedly raised an exception: {err}", UserWarning, stacklevel=1)
