# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import asyncio
import time
from collections.abc import Callable
from typing import override


class Timeout:
    """Basic, no-frills timeout utility.

    This class only does the timekeeping necessary to implement timeouts, users
    of this class need to check expiration and handle accordingly.
    """

    @classmethod
    def ensure_timeout(cls, value: "TimeoutLike") -> "Timeout":
        """Given a timeout or anything that can be used to create a timeout, returns an actual Timeout instance."""
        if isinstance(value, Timeout):
            return value
        return cls(duration=value)

    def __init__(self, duration: float | None = 0):
        super().__init__()
        self.duration = duration
        self._start_time = None
        self.reset()

    def wait_for(self, condition: Callable[[], bool], interval: float = 0):
        while not condition():
            self.check()
            if interval:
                self.sleep(interval)

    def check(self, *, msg: str | None = None):
        """Raises TimeoutError if the timeout has expired."""
        if self.expired:
            if msg:
                msg = f"timeout expired after {format_seconds(self.elapsed)}: {msg}"
            else:
                msg = f"timeout expired after {format_seconds(self.elapsed)}"
            raise TimeoutError(msg)

    def clear(self):
        """Stops the timeout. Call reset() to restart."""
        self._start_time = None

    def reset(self):
        """Restarts the timeout from the current time."""
        self._start_time = time.monotonic()

    @property
    def is_infinite(self) -> bool:
        """Timeouts with a duration of "None" are considered infinite."""
        return self.duration is None

    @property
    def expired(self) -> bool:
        """Whether or not the timeout has expired.
        Timeouts that infinite or not started are not considered expired"""
        expr_time = self.expires
        if expr_time is None:
            return False
        return time.monotonic() > expr_time

    @property
    def expires(self) -> float | None:
        """The absolute time when this timeout expires, or None if the timeout hasn't been started or is infinite"""
        if self._start_time is None or self.is_infinite:
            return None

        assert self.duration is not None
        return self._start_time + self.duration

    @property
    def started(self) -> float | None:
        """The absolute time when the timeout was created or reset(), or None if the timeout has been clear()ed"""
        return self._start_time

    @property
    def elapsed(self) -> float:
        """The relative number of seconds elapsed since the timer was created or reset(), or 0 if the timeout has been clear()ed"""
        if self._start_time is None:
            return 0

        return time.monotonic() - self._start_time

    @property
    def remaining(self) -> float | None:
        """The number of seconds left until the timer expires. If the time has expired, this can be negative."""
        expires = self.expires
        if expires is None:
            return None
        return expires - time.monotonic()

    def sleep(self, duration: float):
        """Sleeps until `duration` has passed or until the timer expires. If the timer has already expired, returns immediately."""
        if not (sleep_time := self.get_sleep_time(duration)):
            return
        time.sleep(sleep_time)

    async def asleep(self, duration: float):
        """Sleeps until `duration` has passed or until the timer expires. If the timer has already expired, returns immediately."""
        if not (sleep_time := self.get_sleep_time(duration)):
            return
        await asyncio.sleep(sleep_time)

    def get_sleep_time(self, duration: float):
        if self.expired:
            return None
        remaining = self.remaining or duration
        return min(remaining, duration)

    def format(self) -> str:
        base = f"{format_seconds(self.elapsed)} out of {format_seconds(self.duration)}"

        if self.started is None:
            return base + " (not started)"

        if self.expired:
            return base + " (expired)"

        return base

    @override
    def __str__(self) -> str:
        return f"Timeout({self.format()})"


TimeoutLike = Timeout | int | float | None


def format_seconds(value: int | float | None) -> str:
    if value is None:
        return "infinite"

    if value < 1:
        return f"{value * 1000:.0f}ms"

    return f"{value:.0f}s"
