# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time as real_time
from dataclasses import dataclass, field

import pytest


@pytest.fixture(scope="function")
def time_stub(monkeypatch: pytest.MonkeyPatch) -> TimeModuleStub:
    stub = TimeModuleStub()
    monkeypatch.setattr(real_time, "sleep", stub.sleep)
    monkeypatch.setattr(real_time, "time", stub.time)
    monkeypatch.setattr(real_time, "time_ns", stub.time_ns)
    monkeypatch.setattr(real_time, "thread_time", stub.thread_time)
    monkeypatch.setattr(real_time, "thread_time_ns", stub.thread_time_ns)
    monkeypatch.setattr(real_time, "monotonic", stub.monotonic)
    monkeypatch.setattr(real_time, "monotonic_ns", stub.monotonic_ns)
    monkeypatch.setattr(real_time, "perf_counter", stub.perf_counter)
    monkeypatch.setattr(real_time, "perf_counter_ns", stub.perf_counter_ns)
    monkeypatch.setattr(real_time, "process_time", stub.process_time)
    monkeypatch.setattr(real_time, "process_time_ns", stub.process_time_ns)
    return stub


@dataclass
class TimeModuleStub:
    """A stub for the time module to be used in tests.
    This allows us to control the passage of time in tests without actually waiting.
    """

    start_ns: int = field(default_factory=real_time.time_ns)
    accumulated_ns: int = 0

    def reset_to_zero(self) -> None:
        """Resets time to zero"""
        self.start_ns = 0
        self.accumulated_ns = 0

    def reset_to_real(self):
        """Resets time to the real current time"""
        self.start_ns = real_time.time_ns()
        self.accumulated_ns = 0

    def advance(self, secs: float) -> None:
        self.accumulated_ns += _s_to_ns(secs)

    def sleep(self, secs: float) -> None:
        self.advance(secs)

    def time(self) -> float:
        return _ns_to_s(self.time_ns())

    def time_ns(self) -> int:
        return self.start_ns + self.accumulated_ns

    def thread_time(self) -> float:
        return _ns_to_s(self.thread_time_ns())

    def thread_time_ns(self) -> int:
        return self.accumulated_ns

    def monotonic(self) -> float:
        return self.time()

    def monotonic_ns(self) -> int:
        return self.time_ns()

    def perf_counter(self) -> float:
        return self.monotonic()

    def perf_counter_ns(self) -> int:
        return self.monotonic_ns()

    def process_time(self) -> float:
        return self.thread_time()

    def process_time_ns(self) -> int:
        return self.thread_time_ns()


def _ns_to_s(ns: int) -> float:
    return float(ns) * 0.000_000_001


def _s_to_ns(s: float) -> int:
    return int(s * 1_000_000_000)
