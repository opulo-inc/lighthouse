# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import asyncio
import contextvars
import enum
from collections.abc import Coroutine
from contextlib import suppress
from dataclasses import InitVar, dataclass, field
from types import NoneType
from typing import Any, Final, Literal, overload


class _Nothing(enum.Enum):
    NOTHING = enum.auto()


NothingType = Literal[_Nothing.NOTHING]
NOTHING: Final[NothingType] = _Nothing.NOTHING

_current_suspend_resumer_helper: contextvars.ContextVar[SuspendResumeHelper[Any, Any]] = contextvars.ContextVar(
    "_current_suspend_resumer_helper"
)


async def suspend[SuspendT: Any = NoneType, ResumeT: Any = NoneType](value: SuspendT) -> ResumeT:
    """Global convenience function to suspend the current task and wait for a resume value."""
    helper = _current_suspend_resumer_helper.get()
    return await helper.suspend(value)


@dataclass
class SuspendResumeHelper[SuspendT: Any = NoneType, ResumeT: Any = NoneType]:
    coro: InitVar[Coroutine]
    loop: InitVar[asyncio.AbstractEventLoop | Literal["new", "existing"]] = "new"

    _coro: Coroutine = field(init=False)
    _task: asyncio.Task = field(init=False)
    _last_suspend_value: SuspendT | NothingType = field(init=False, default=NOTHING)
    _suspend_future: asyncio.Future[SuspendT] | None = field(init=False, default=None)
    _resume_future: asyncio.Future[ResumeT] | None = field(init=False, default=None)
    _run_until_end: bool = field(init=False, default=False)

    def __post_init__(self, coro: Coroutine, loop: asyncio.AbstractEventLoop | Literal["new", "existing"]):
        match loop:
            case "new":
                loop_ = asyncio.new_event_loop()
            case "existing":
                loop_ = asyncio.get_event_loop()
            case _:
                loop_ = loop

        self._coro = coro
        self._task = loop_.create_task(self._run_task())

    async def _run_task(self) -> Any:
        _current_suspend_resumer_helper.set(self)
        return await self._coro

    def done(self) -> bool:
        """True if the task was started and is done - completed, cancelled, or raised an exception."""
        task = self._task
        return task.done()

    def cancelled(self) -> bool:
        """True if the task was started and was cancelled."""
        task = self._task
        return task.cancelled()

    def complete(self) -> bool:
        """True if the task was started and completed without being cancelled or raising an exception."""
        task = self._task
        return task.done() and not task.cancelled() and not task.exception()

    def suspended(self) -> bool:
        """True if the task was started and is currently suspended, waiting for a resume."""
        if not self._resume_future or not self._suspend_future:
            return False
        return self._suspend_future.done() and not self._resume_future.done()

    @overload
    def last_suspend_value(self) -> SuspendT | NothingType: ...
    @overload
    def last_suspend_value[DefaultT](self, *, default: DefaultT) -> SuspendT | DefaultT: ...

    def last_suspend_value[DefaultT](
        self, *, default: DefaultT | NothingType = NOTHING
    ) -> SuspendT | DefaultT | NothingType:
        return self._last_suspend_value if self._last_suspend_value is not NOTHING else default

    @overload
    def run_until_suspend(self) -> SuspendT: ...
    @overload
    def run_until_suspend[DefaultT](self, *, default: DefaultT) -> SuspendT | DefaultT: ...
    def run_until_suspend[DefaultT](self, *, default: DefaultT | NothingType = NOTHING) -> SuspendT | DefaultT:
        if self._task.done():
            if default is not NOTHING:
                return default
            raise TaskEndedError()

        loop = self._task.get_loop()

        if self._resume_future is not None and not self._resume_future.done():
            msg = "Cannot call run_until_suspend() while already suspended."
            raise asyncio.InvalidStateError(msg)

        self._suspend_future = loop.create_future()
        self._resume_future = loop.create_future()

        try:
            self._last_suspend_value = loop.run_until_complete(self._await_suspend_or_done(self._suspend_future))
        except TaskEndedError:
            if default is not NOTHING:
                return default
        else:
            return self._last_suspend_value

        raise TaskEndedError()

    def resume_and_run_until_end(self, resume_value: ResumeT | NothingType = NOTHING) -> None:
        if self._task.done():
            return self._task.result()

        loop = self._task.get_loop()
        self._suspend_future = loop.create_future()
        self._resume_future = loop.create_future()

        if resume_value is NOTHING:
            self._resume_future.set_exception(SuspendError())
        else:
            self._resume_future.set_result(resume_value)

        self._run_until_end = True
        return loop.run_until_complete(self._task)

    def resume(self, value: ResumeT):
        assert self._resume_future is not None
        self._resume_future.set_result(value)

    def safe_resume(self, value: ResumeT):
        if self._resume_future is None or self._resume_future.done():
            return
        self._resume_future.set_result(value)

    def cancel(self):
        task = self._task
        if task.done():
            return

        loop = task.get_loop()
        task.cancel()

        with suppress(asyncio.CancelledError):
            loop.run_until_complete(task)

        # Closing here avoids the "coroutine was never awaited" RuntimeWarning.
        self._coro.close()

    async def suspend(self, value: SuspendT) -> ResumeT:
        assert self._suspend_future is not None
        assert self._resume_future is not None

        if self._run_until_end:
            return await self._resume_future

        self._suspend_future.set_result(value)
        return await self._resume_future

    async def _await_suspend_or_done[DefaultT](self, suspend_future: asyncio.Future[SuspendT]) -> SuspendT:
        task = self._task
        futures = filter(None, [suspend_future, task])
        done, _ = await asyncio.wait(futures, return_when=asyncio.FIRST_COMPLETED)
        if suspend_future in done:
            return suspend_future.result()
        if task in done and (task.exception() or task.cancelled()):
            task.result()
        raise TaskEndedError()

    def __next__(self) -> SuspendT | NoneType:
        try:
            return self.run_until_suspend()
        except TaskEndedError as err:
            raise StopIteration() from err


class TaskEndedError(Exception):
    def __init__(self, *args: object) -> NoneType:
        super().__init__("task ended", *args)


class SuspendError(Exception):
    def __init__(self, *args: object) -> NoneType:
        super().__init__("suspend() can not be called after run_until_end() is called", *args)
