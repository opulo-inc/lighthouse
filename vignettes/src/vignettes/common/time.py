# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Time-related helpers"""


import time


class MeasureTime:
    elapsed: float | None

    def __init__(self):
        self._start = None
        self.elapsed = None

    def start(self):
        assert self._start is None
        self._start = time.perf_counter()

    def end(self):
        assert self._start is not None
        self.elapsed = time.perf_counter() - self._start
        self._start = None
        return self.elapsed

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, type, value, traceback) -> None:  # noqa: A002
        self.end()
