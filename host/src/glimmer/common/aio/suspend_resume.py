# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import asyncio
import contextvars
import enum
import weakref
from collections.abc import Coroutine
from contextlib import contextmanager, suppress
from dataclasses import InitVar, dataclass, field
from types import NoneType
from typing import Any, Final, Literal


class _Nothing(enum.Enum):
    NOTHING = enum.auto()


NothingType = Literal[_Nothing.NOTHING]
NOTHING: Final[NothingType] = _Nothing.NOTHING


_current_suspend_resumer_helper: contextvars.ContextVar[weakref.ReferenceType[SuspendResumeHelper[Any, Any]]] = (
    contextvars.ContextVar("_current_suspend_resumer_helper")
)


async def suspend[SuspendT: Any = NoneType, ResumeT: Any = NoneType](value: SuspendT) -> ResumeT:
    """Global convenience function to suspend the current task and wait for a resume value."""
    helper_ref = _current_suspend_resumer_helper.get()
    assert helper_ref is not None, "suspend() called outside of a SuspendResumeHelper context"
    helper = _current_suspend_resumer_helper.get()()
    assert helper is not None, "suspend() could not resolve helper, was it garbage collected?"
    return await helper.suspend(value)


@dataclass
class SuspendResumeHelper[SuspendT: Any = NoneType, ResumeT: Any = NoneType, ResultT: Any = Any]:
    coro: InitVar[Coroutine[Any, Any, ResultT]]
    loop: InitVar[asyncio.AbstractEventLoop | Literal["new", "existing"]] = "new"

    _coro: Coroutine = field(init=False)
    _task: asyncio.Task = field(init=False)
    _owned_loop: asyncio.AbstractEventLoop | None = field(init=False, default=None)
    _started: bool = field(init=False, default=False)
    _last_suspend_value: SuspendT | NothingType = field(init=False, default=NOTHING)
    _suspend_future: asyncio.Future[SuspendT] | None = field(init=False, default=None)
    _resume_future: asyncio.Future[ResumeT] | None = field(init=False, default=None)

    def __post_init__(self, coro: Coroutine, loop: asyncio.AbstractEventLoop | Literal["new", "existing"]):
        match loop:
            case "new":
                loop_ = asyncio.new_event_loop()
                self._owned_loop = loop_
            case "existing":
                loop_ = asyncio.get_event_loop()
            case _:
                loop_ = loop

        self._coro = coro
        # NOTE: We use a weak reference to avoid circular references between the helper and the task, allowing garbage
        # collection to clean up the helper when it goes out of scope.
        self._task = loop_.create_task(_task_wrapper(weakref.ref(self), self._coro))

    def __del__(self):
        self._cleanup()

    # Introspection

    def started(self) -> bool:
        """True if the task was started."""
        return self._started

    def done(self) -> bool:
        """True if the task is done - completed, cancelled, or raised an exception."""
        return self._task.done()

    def cancelled(self) -> bool:
        return self._task.cancelled()

    def complete(self) -> bool:
        """True if the task was started and completed without being cancelled or raising an exception."""
        task = self._task
        return task.done() and not task.cancelled() and not task.exception()

    def result(self) -> ResultT:
        """The result of the task if it's done, raises InvalidStateError if not complete."""
        return self._task.result()

    def suspended(self) -> bool:
        """True if is currently suspended, waiting for a resume."""
        if not self._resume_future or not self._suspend_future:
            return False
        return self._suspend_future.done() and not self._resume_future.done()

    # High-level API for stepping through the task

    def step(self, value: ResumeT | NothingType = NOTHING) -> SuspendT | ResultT:
        with self._cleanup_on_error():
            self._try_set_resume(value)
            return self._run_task_until_suspend_or_end()

    def step_expect_suspend(self, value: ResumeT | NothingType = NOTHING) -> SuspendT:
        with self._cleanup_on_error():
            self._try_set_resume(value)
            return self._run_task_expect_suspend()

    def step_expect_return(self, value: ResumeT | NothingType = NOTHING) -> ResultT:
        with self._cleanup_on_error():
            self._try_set_resume(value)
            return self._run_task_expect_return()

    # Lower-level APIs for interacting with the task.

    def set_resume(self, value: ResumeT):
        self._try_set_resume(value)

    async def suspend(self, value: SuspendT) -> ResumeT:
        task = self._task
        if task.cancelled() or task.cancelling():
            raise asyncio.CancelledError()

        assert self._suspend_future is not None
        assert self._resume_future is not None

        self._suspend_future.set_result(value)
        return await self._resume_future

    def cancel(self):
        self._cleanup()

    # Implementation helpers

    def _try_set_resume(self, value: ResumeT | NothingType = NOTHING):
        if self.done():
            msg = "tried to resume task that is already done"
            raise asyncio.InvalidStateError(msg)

        if self.suspended():
            if value is NOTHING:
                msg = "tried to resume suspended task without resume value"
                raise asyncio.InvalidStateError(msg)

            self._ensure_resume_future().set_result(value)

        elif value is not NOTHING:
            msg = "tried to resume task that is not suspended"
            raise asyncio.InvalidStateError(msg)

    def _ensure_resume_future(self) -> asyncio.Future[ResumeT]:
        fut = self._resume_future
        if fut is None or fut.done():
            msg = "task is not suspended and can not be resumed"
            raise asyncio.InvalidStateError(msg)
        return fut

    def _run_task_until_suspend_or_end(self) -> SuspendT | ResultT:
        try:
            return self._block_until_waiter()
        except _TaskEndedError:
            return self.result()

    def _run_task_expect_suspend(self):
        try:
            return self._block_until_waiter()
        except _TaskEndedError:
            msg = "task did not suspend"
            raise asyncio.InvalidStateError(msg) from None

    def _run_task_expect_return(self):
        try:
            self._block_until_waiter()
        except _TaskEndedError:
            return self.result()
        else:
            msg = "task did not return"
            raise asyncio.InvalidStateError(msg)

    def _block_until_waiter(self):
        loop = self._task.get_loop()

        if self._resume_future is not None and not self._resume_future.done():
            msg = "task is suspended"
            raise asyncio.InvalidStateError(msg)

        self._suspend_future = loop.create_future()
        self._resume_future = loop.create_future()

        self._last_suspend_value = loop.run_until_complete(self._waiter(self._suspend_future))
        return self._last_suspend_value

    # Asyncio machinery

    async def _waiter[DefaultT](self, suspend_future: asyncio.Future[SuspendT]) -> SuspendT:
        self._started = True
        task = self._task
        futures = filter(None, [suspend_future, task])

        done, _ = await asyncio.wait(futures, return_when=asyncio.FIRST_COMPLETED)

        if suspend_future in done:
            return suspend_future.result()

        if task in done and (task.exception() or task.cancelled()):
            task.result()

        raise _TaskEndedError()

    # Cleanup

    @contextmanager
    def _cleanup_on_error(self):
        try:
            yield
        except Exception:
            self._cleanup()
            raise

    def _cleanup(self):
        try:
            self._cleanup_task()
            self._cleanup_loop()
            self._cleanup_coro()

        finally:
            self._suspend_future = None
            self._resume_future = None

    def _cleanup_task(self):
        task = self._task
        if task.done():
            return

        loop = task.get_loop()
        task.cancel()

        with suppress(asyncio.CancelledError, ValueError):
            loop.run_until_complete(task)

    def _cleanup_loop(self):
        if not self._owned_loop:
            return
        self._owned_loop.close()
        self._owned_loop = None

    def _cleanup_coro(self):
        # Closing here avoids the "coroutine was never awaited" RuntimeWarning. We also ignore ValueError raised by
        # close() if the coroutine is suspended.
        with suppress(ValueError):
            self._coro.close()


async def _task_wrapper[S, R, T](helper_ref: weakref.ReferenceType[SuspendResumeHelper[S, R, T]], coro: Coroutine) -> T:
    _current_suspend_resumer_helper.set(helper_ref)
    return await coro


class _TaskEndedError(Exception):
    pass
