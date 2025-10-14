# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field

from loglady import Logger

from glimmer.common import logging

from .call_queue_worker import CallQueueWorker


@dataclass(kw_only=True, slots=True)
class StepTask:
    step_fn: Callable[[], None]
    worker: CallQueueWorker = field(repr=False)

    _paused_event: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _log: Logger = field(init=False, hash=False, repr=False)

    def __post_init__(self):
        self._log = logging.bind(prefix="step_task")

    @property
    def is_paused(self) -> bool:
        return self._paused_event.is_set()

    @property
    def is_running(self) -> bool:
        return self.worker.is_running

    def stop(self, timeout: float | None = None):
        self.worker.stop(timeout=timeout)

    def pause(self):
        self._paused_event.set()

    def resume(self):
        self._paused_event.clear()
        self._step_soon()

    def step_now(self):
        # NOTE: Runs the step function even if paused.
        promise = self.worker.run_now(self._step)

        if promise is None:
            return None

        return promise.result()

    def wait(self, timeout: float | None = None):
        current = self.worker.current
        if not current:
            return

        current.result(timeout=timeout)

    def run_until_stopped(self, timeout: float | None = None):
        if self.is_paused:
            self.resume()

        self.worker.wait_stopped()

    def run_until_paused(self, timeout: float | None = None):
        if self.is_paused:
            self.resume()

        if not self._paused_event.wait(timeout=timeout):
            raise TimeoutError()

    #
    # Internals
    #

    def _step_soon(self):
        return self.worker.run_soon(self._step)

    def _step(self):
        if not self.is_running:
            return

        self.step_fn()

        if not self.is_paused:
            self._step_soon()
