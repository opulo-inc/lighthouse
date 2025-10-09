# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
from collections.abc import Iterator
from threading import RLock
from typing import override


class iter_locked(Iterator):  # noqa: N801
    """Convert an iterable into an iterator that performs iteration using locks, making iteration threadsafe"""

    # See https://github.com/python/cpython/pull/138261

    def __init__(self, it):
        super().__init__()
        self._it = iter(it)
        self._lock = RLock()

    @override
    def __next__(self):
        with self._lock:
            return next(self._it)


def count(start: int = 0, step: int = 1) -> Iterator[int]:
    """Like `itertools.count()`, but threadsafe. Useful for thread-safe sequence numbers."""
    return iter_locked(itertools.count(start=start, step=step))
