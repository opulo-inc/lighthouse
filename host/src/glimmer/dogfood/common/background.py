# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: Move this into `glimmer.common`
# TODO: Tests

"""
Manager for background tasks via a simple thread pool executor.

Mostly a simple thread-based version of https://aiojobs.readthedocs.io/en/stable/index.html#
"""

from __future__ import annotations

import asyncio
import contextvars
import functools
import threading
from collections.abc import Awaitable, Callable
from concurrent.futures import CancelledError, Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Final, Protocol, cast, override

from glimmer.common import logging
from glimmer.dogfood.common import lifespan


def default_exception_handler(context: ExceptionContext):
    log = context.scheduler.log
    log.exception(
        "unhandled exception in background job",
        err=context.exception,
        func=context.job.func,
    )


@dataclass(kw_only=True, repr=False, slots=True)
class Schedulers(lifespan.SupportsLifespan):
    _schedulers: dict[str, Scheduler] = field(repr=False, init=False, default_factory=dict)
    _started: bool = False

    def add(self, scheduler: Scheduler):
        if self._started:
            msg = "can not add scheduler after starting"
            raise RuntimeError(msg)

        self._schedulers[scheduler.name] = scheduler

    def get(self, name: str) -> Scheduler:
        return self._schedulers[name]

    @override
    def lifespan(self):
        self._started = True

        try:
            with lifespan.enter(*self._schedulers.values()):
                yield self
        finally:
            self._schedulers.clear()


@dataclass(kw_only=True, slots=True)
class Scheduler(lifespan.SupportsLifespan):
    name: str = "default"
    concurrency: int = 1
    shutdown_timeout: float | None = None
    exception_handler: ExceptionHandler = default_exception_handler
    log: logging.Logger = field(init=False, repr=False)

    _executor: ThreadPoolExecutor | None = field(init=False, repr=False, default=None)
    _pending: set[Future] = field(init=False, repr=False, default_factory=set)

    def __post_init__(self):
        self.log = logging.bind(prefix=f"background.scheduler:{self.name}")

    @property
    def pending_count(self):
        """Return the number of pending jobs, this might be incorrect since it does not lock the internal set."""
        return len(self._pending)

    def spawn[**P, R](self, func: Callable[P, R], /, *args: P.args, **kwargs: P.kwargs) -> Job[R]:
        if not self._executor:
            msg = "attempted spawn() on scheduler before startup()"
            raise RuntimeError(msg)

        ctx = contextvars.copy_context()
        ctx_call = functools.partial(ctx.run, func, *args, **kwargs)

        future = self._executor.submit(ctx_call)

        job = Job(
            func=func,
            _scheduler=self,
            _future=cast(Future[R], future),
        )

        self._pending.add(future)

        return job

    def wrap[**P, R](self, func: Callable[P, R]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            return await self.spawn(func, *args, **kwargs)

        return wrapper

    @override
    def lifespan(self):
        self.startup()
        try:
            yield self
        finally:
            self.shutdown()

    def startup(self):
        if self._executor is not None:
            msg = "attempted startup() on already started scheduler"
            raise RuntimeError(msg)

        self._executor = ThreadPoolExecutor(
            max_workers=self.concurrency,
            thread_name_prefix=f"bg-{self.name}",
        )

    def shutdown(self):
        # Like asyncio, run the actual shutdown in another thread since Executor.shutdown() doesn't accept a timeout
        # argument.
        if not self._executor:
            return True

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

    def _handle_job_done(self, job: Job, future: Future):
        self._pending.discard(future)


@dataclass
class Job[R = Any]:
    func: Final[Callable]

    _scheduler: Final[Scheduler]
    _future: Final[Future[R]]
    _was_observed: bool = field(init=False, repr=False, default=False)
    _was_cancelled: bool = field(init=False, repr=False, default=False)

    def __post_init__(self):
        self._future.add_done_callback(self._handle_future_done)

    def wait(self, timeout: float | None) -> R:
        self._was_observed = True
        return self._future.result(timeout=timeout)

    def cancel(self) -> bool:
        self._was_cancelled = True
        return self._future.cancel()

    def __await__(self):
        return asyncio.futures.wrap_future(self._future).__await__()

    def _handle_future_done(self, _):
        scheduler = self._scheduler
        scheduler._handle_job_done(self, self._future)  # pyright: ignore[reportPrivateUsage]

        if self._was_observed:
            return

        err = self._future.exception()

        match err:
            case None:
                return
            case CancelledError() if self._was_cancelled:
                return
            case _:
                self._scheduler.exception_handler(
                    ExceptionContext(
                        scheduler=self._scheduler,
                        job=self,
                        exception=err,
                    ),
                )


@dataclass(kw_only=True, slots=True, frozen=True)
class ExceptionContext:
    scheduler: Scheduler
    job: Job
    exception: BaseException


class ExceptionHandler(Protocol):
    def __call__(self, context: ExceptionContext): ...
