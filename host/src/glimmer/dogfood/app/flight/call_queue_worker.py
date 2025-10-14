# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import queue
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass, field

from loglady import Logger

from glimmer.common import logging
from glimmer.common.threading import CallQueue, CancelledError, LoopingThread, Promise, QueuedCall, QueuedCallFn
from glimmer.common.threading.itertools import count

# TODO: This should probably live in glimmer.common.threading.


@dataclass(kw_only=True, slots=True)
class CallQueueWorker:
    name: str

    current: Promise | None = field(default=None, repr=False, init=False)

    _thread: LoopingThread = field(init=False, repr=False)
    _queue: CallQueue = field(init=False, repr=False, default_factory=CallQueue)
    _sequence_numbers: Iterator[int] = field(init=False, default_factory=count)
    _log: Logger = field(init=False, hash=False, repr=False)

    def __post_init__(self):
        self._log = logging.bind(prefix=self.name)
        self._thread = LoopingThread(
            self._loop,
            name_=self.name,
            daemon=True,
        )

    @property
    def is_running(self) -> bool:
        return self._thread.is_alive and not self._thread.promise.settled

    def start(self) -> bool:
        if self._thread.was_started:
            return True

        if self._thread.stopped:
            return False

        self._thread.start()
        self._log.info("started")

        return True

    def stop(self, timeout: float | None = None):
        self._log.debug("stopping, terminating queue...")
        self._queue.terminate()
        self._log.debug("queue terminated, stopping thread...")
        self._thread.stop(timeout=timeout)
        self._log.info("stopped")

    def wait_stopped(self, timeout: float | None = None):
        with suppress(CancelledError):
            self._thread.promise.result(timeout=timeout)

    def run_now(self, fn: QueuedCallFn) -> Promise | None:
        self._log.debug("enqueuing task...")

        promise = self.run_soon(fn)

        if promise is None:
            self._log.debug("worker stopped, task did not run")
            return None

        self._log.debug("waiting for task to complete...")
        promise.result()

        self._log.debug("task complete", promise=promise)

        return promise

    def run_soon(self, fn: QueuedCallFn) -> Promise | None:
        if not self.start():
            self._log.warning("worker is dead")
            return None

        call = self._queue.put(QueuedCall(fn=fn))

        promise = call.promise

        return promise

    @property
    def is_idle(self):
        return self._queue.is_empty and (self.current is None or self.current.settled)

    def wait_idle(self, timeout: float | None = None):
        if self.is_idle:
            return

        # TODO: Not sure about the semantics here. This isn't so much waiting until idle as it is waiting for all
        # previous tasks to finish.
        promise = self.run_now(lambda: None)

        if not promise:
            return

        promise.result(timeout=timeout)

    def _loop(self):
        seq = next(self._sequence_numbers)
        log = self._log.prefix(f"{self.name} {seq}")

        try:
            call = self._queue.get(block=True, timeout=5)
        except queue.Empty:
            return
        except queue.ShutDown:
            log.debug("queue shutdown")
            return

        self.current = call.promise
        call.run()
