# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final

from loglady import Logger

from glimmer.common import logging
from glimmer.common.events import Emitter
from glimmer.common.threading import Promise

from .call_queue_worker import CallQueueWorker


@dataclass(kw_only=True, slots=True)
class StepTask:
    step_fn: Callable[[], None]
    worker: CallQueueWorker = field(repr=False)

    on_done: Final[Emitter[Promise]] = field(default_factory=Emitter, init=False, repr=False)

    # NOTE: Keep track of our pending task here instead of relying on `worker.current`, since that is only set once
    # the task starts, and we need to keep up with this as soon as the task is enqueued.
    _pending: Promise | None = field(default=None, init=False, repr=False)
    _paused_event: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _log: Logger = field(init=False, hash=False, repr=False)

    def __post_init__(self):
        self._log = logging.bind(prefix="step_task")

    @property
    def is_paused(self) -> bool:
        return self._paused_event.is_set()

    @property
    def is_pending(self) -> bool:
        pending = self._pending
        if not pending:
            return False
        return not pending.settled

    @property
    def is_worker_running(self) -> bool:
        return self.worker.is_running

    def stop(self, timeout: float | None = None):
        self.worker.stop(timeout=timeout)

    def pause(self):
        self._paused_event.set()

    def resume(self):
        self._paused_event.clear()
        self._step_soon()

    def step_soon(self):
        # NOTE: Runs the step function even if paused.
        self._step_soon()

    def step_now(self, *, timeout: float | None = None):
        # NOTE: Runs the step function even if paused.
        self.step_soon()
        self.wait(timeout=timeout)

    def wait(self, *, timeout: float | None = None):
        pending = self._pending
        if not pending:
            return

        pending.result(timeout=timeout)

    def run_until_stopped(self, *, timeout: float | None = None):
        if self.is_paused:
            self.resume()

        self.worker.wait_stopped(timeout=timeout)

    def run_until_paused(self, *, timeout: float | None = None):
        if self.is_paused:
            self.resume()

        if not self._paused_event.wait(timeout=timeout):
            raise TimeoutError()

    #
    # Internals
    #

    def _step_soon(self):
        self._pending = pending = self.worker.run_soon(self._step)

        if pending is not None:
            pending.add_settled_callback(self.on_done.fire)

        return pending

    def _step(self):
        if not self.is_worker_running:
            return

        self.step_fn()

        if not self.is_paused:
            self._step_soon()
