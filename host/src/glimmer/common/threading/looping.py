# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import threading
from dataclasses import dataclass, field
from typing import override

from .base import BaseThread


@dataclass
class LoopingThread(BaseThread):
    """Runs the given function in a loop in a separate thread, until stop()
    is called or the thread's promise is settled."""

    _not_paused: threading.Event = field(init=False, default_factory=threading.Event, repr=False)
    _did_pause: threading.Event = field(init=False, default_factory=threading.Event, repr=False)

    def __post_init__(self, fn, args, kwargs, name_, daemon):
        """Initialize the LoopingThread with a function to run in a loop."""
        super().__post_init__(fn, args, kwargs, name_, daemon)
        self._not_paused.set()
        # Make sure the thread gets resumed when the promise is settled.
        self.promise.add_settled_callback(lambda _: self.resume())

    @override
    def _main(self):
        while not self.promise.settled:
            if not self._not_paused.is_set():
                self._did_pause.set()

            # Don't sleep forever, since it's technically possible that the
            # promise gets cancelled without notifying the pause event, which
            # would deadlock the thread.
            if not self._not_paused.wait(timeout=5):
                continue
            self._did_pause.clear()

            # Re-check the promise here, since it could've been cancelled while waiting on paused
            if self.promise.settled:
                break

            try:
                self._fn(*self._args, **self._kwargs)
            except BaseException as exc:  # noqa: BLE001
                if not self.promise.settled:
                    self.promise.reject(exc)
                break

        del self._fn, self._args, self._kwargs

    @override
    def stop(self, timeout: float | None = None):
        _ = self.promise.cancel()
        self._not_paused.set()
        super().stop(timeout=timeout)

    def pause(self):
        self._not_paused.clear()

    def wait_paused(self, timeout: float | None = None) -> bool:
        """Request the thread to pause and wait until it hit the pause point. Returns False if the timeout was reached."""
        self.pause()
        return not self._did_pause.wait(timeout=timeout)

    def resume(self):
        self._not_paused.set()
