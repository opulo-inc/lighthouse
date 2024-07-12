# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import threading
from typing import override

from .base import BaseThread


class LoopingThread(BaseThread):
    """Runs the given function in a loop in a separate thread, until stop()
    is called or the thread's promise is settled."""

    _not_paused: threading.Event

    def __init__(self, fn, args=(), kwargs=None, *, name: str | None = None, daemon: bool = False):
        super().__init__(fn=fn, args=args, kwargs=kwargs, name=name, daemon=daemon)
        self._not_paused = threading.Event()
        self._not_paused.set()

        # Make sure the thread gets resumed when the promise is settled.
        self.promise.add_settled_callback(lambda _: self.resume())

    @override
    def _main(self):
        while not self.promise.settled:
            # Don't sleep forever, since it's technically possible that the
            # promise gets cancelled without notifying the pause event, which
            # would deadlock the thread.
            if not self._not_paused.wait(timeout=5):
                continue

            try:
                self._fn(*self._args, **self._kwargs)
            except BaseException as exc:  # noqa: BLE001
                if not self.promise.settled:
                    self.promise.reject(exc)
                break

        del self._fn, self._args, self._kwargs

    @override
    def stop(self, timeout: float | None = None):
        self._not_paused.set()
        _ = self.promise.cancel()
        super().stop(timeout=timeout)

    def pause(self):
        self._not_paused.clear()

    def resume(self):
        self._not_paused.set()
