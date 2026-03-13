# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from concurrent.futures import CancelledError, InvalidStateError
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from .scheduler import Job, Scheduler

__all__ = [
    "CancelledError",
    "ExceptionContext",
    "ExceptionHandler",
    "InvalidStateError",
    "default_exception_handler",
    "noop_exception_handler",
]


@dataclass(kw_only=True, slots=True, frozen=True)
class ExceptionContext:
    scheduler: Scheduler
    job: Job
    exception: BaseException


class ExceptionHandler(Protocol):
    def __call__(self, context: ExceptionContext): ...


def default_exception_handler(context: ExceptionContext):
    log = context.scheduler.log
    log.exception(
        "unhandled exception in background job",
        err=context.exception,
        func=context.job.func,
    )


def noop_exception_handler(context: ExceptionContext):
    pass
