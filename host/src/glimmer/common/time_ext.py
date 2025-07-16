# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time

NANOSECONDS_PER_MILLISECOND = 1_000_000


def time_ms() -> int:
    """Returns the current time since epoch in milliseconds.

    Useful specifically for sending timestamps to web clients, since JavaScript's `Date.now()` also returns milliseconds
    since epoch.
    """
    return time.time_ns() // NANOSECONDS_PER_MILLISECOND


def monotonic_ms() -> int:
    """Like `time_ms`, but uses a monotonic clock."""
    return time.monotonic_ns() // NANOSECONDS_PER_MILLISECOND
