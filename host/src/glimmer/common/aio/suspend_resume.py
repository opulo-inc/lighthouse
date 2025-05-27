# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import asyncio
import enum
from collections.abc import Coroutine
from contextlib import suppress
from dataclasses import dataclass, field
from types import NoneType
from typing import Any, Final, Literal, overload


class _Nothing(enum.Enum):
    NOTHING = enum.auto()


NothingType = Literal[_Nothing.NOTHING]
NOTHING: Final[NothingType] = _Nothing.NOTHING


@dataclass
class SuspendResumeHelper[SuspendT: Any = NoneType, ResumeT: Any = NoneType]:
    task: asyncio.Task | None = None
    _last_suspend_value: SuspendT | NothingType = field(init=False, default=NOTHING)
    _suspend_future: asyncio.Future[SuspendT] | None = field(init=False, default=None)
    _resume_future: asyncio.Future[ResumeT] | None = field(init=False, default=None)
    _run_until_end: bool = field(init=False, default=False)

    def is_done(self):
        task = self.task
        return task is not None and task.done()

    def is_cancelled(self):
        task = self.task
        return task is not None and task.cancelled()

    def is_complete(self):
        task = self.task
        return task is not None and task.done() and not task.cancelled() and not task.exception()

    @overload
    def last_suspend_value(self) -> SuspendT | NothingType: ...
    @overload
    def last_suspend_value[DefaultT](self, *, default: DefaultT) -> SuspendT | DefaultT: ...

    def last_suspend_value[DefaultT](
        self, *, default: DefaultT | NothingType = NOTHING
    ) -> SuspendT | DefaultT | NothingType:
        return self._last_suspend_value if self._last_suspend_value is not NOTHING else default

    def create_task(self, coro: Coroutine, loop: asyncio.AbstractEventLoop | Literal["new", "existing"] = "new"):
        assert self.task is None, "task already set"
        match loop:
            case "new":
                loop_ = asyncio.new_event_loop()
            case "existing":
                loop_ = asyncio.get_event_loop()
            case _:
                loop_ = loop
        self.task = loop_.create_task(coro)
        return self.task

    @overload
    def run_until_suspend(self) -> SuspendT: ...
    @overload
    def run_until_suspend[DefaultT](self, *, default: DefaultT) -> SuspendT | DefaultT: ...
    def run_until_suspend[DefaultT](self, *, default: DefaultT | NothingType = NOTHING) -> SuspendT | DefaultT:
        assert self.task, "task must be set before calling run_until_suspend()"
        if self.task.done():
            if default is not NOTHING:
                return default
            raise TaskEndedError()

        loop = self.task.get_loop()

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
        assert self.task, "task must be set before calling run_until_end()"
        if self.task.done():
            return self.task.result()

        loop = self.task.get_loop()
        self._suspend_future = loop.create_future()
        self._resume_future = loop.create_future()

        if resume_value is NOTHING:
            self._resume_future.set_exception(SuspendError())
        else:
            self._resume_future.set_result(resume_value)

        self._run_until_end = True
        return loop.run_until_complete(self.task)

    def is_suspended(self) -> bool:
        return self._resume_future is not None and not self._resume_future.done()

    def resume(self, value: ResumeT):
        assert self._resume_future is not None
        self._resume_future.set_result(value)

    def cancel(self):
        task = self.task
        if task is None or task.done():
            return

        loop = task.get_loop()
        task.cancel()

        with suppress(asyncio.CancelledError):
            loop.run_until_complete(task)

    async def suspend(self, value: SuspendT) -> ResumeT:
        assert self._suspend_future is not None
        assert self._resume_future is not None

        if self._run_until_end:
            return await self._resume_future

        self._suspend_future.set_result(value)
        return await self._resume_future

    async def _await_suspend_or_done[DefaultT](self, suspend_future: asyncio.Future[SuspendT]) -> SuspendT:
        task = self.task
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
