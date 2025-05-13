# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import asyncio
from collections.abc import Coroutine
from contextlib import suppress
from dataclasses import dataclass
from types import NoneType
from typing import Any, Literal


class _MissingType:
    pass


MISSING = _MissingType()


@dataclass
class SuspendResumeHelper[SuspendT: Any = NoneType, ResumeT: Any = NoneType]:
    task: asyncio.Task | None = None
    _suspend_future: asyncio.Future[SuspendT] | None = None
    _resume_future: asyncio.Future[ResumeT] | None = None
    _run_until_end: bool = False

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

    def run_until_suspend[DefaultT](self, default: DefaultT | _MissingType = MISSING) -> SuspendT | DefaultT:
        assert self.task, "task must be set before calling run_until_suspend()"
        if self.task.done():
            if not isinstance(default, _MissingType):
                return default
            raise TaskEndedError()

        loop = self.task.get_loop()

        self._suspend_future = loop.create_future()
        self._resume_future = loop.create_future()

        try:
            return loop.run_until_complete(self._await_request_or_done(self._suspend_future))

        except TaskEndedError:
            if not isinstance(default, _MissingType):
                return default

        raise TaskEndedError()

    def run_until_end(self, resume_value: ResumeT | _MissingType = MISSING) -> None:
        assert self.task, "task must be set before calling run_until_end()"
        if self.task.done():
            return self.task.result()

        loop = self.task.get_loop()
        self._suspend_future = loop.create_future()
        self._resume_future = loop.create_future()

        if isinstance(resume_value, _MissingType):
            self._resume_future.set_exception(SuspendError())
        else:
            self._resume_future.set_result(resume_value)

        self._run_until_end = True
        return loop.run_until_complete(self.task)

    def resume(self, value: ResumeT):
        assert self._resume_future is not None
        self._resume_future.set_result(value)

    def cancel(self):
        if self.task is None:
            return

        self.task.cancel()

        with suppress(asyncio.CancelledError):
            self.task.get_loop().run_until_complete(self.task)

    async def suspend(self, value: SuspendT) -> ResumeT:
        assert self._suspend_future is not None
        assert self._resume_future is not None

        if self._run_until_end:
            return await self._resume_future

        self._suspend_future.set_result(value)
        return await self._resume_future

    async def _await_request_or_done[DefaultT](self, suspend_future: asyncio.Future[SuspendT]) -> SuspendT:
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
