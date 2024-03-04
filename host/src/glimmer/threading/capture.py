# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import io
import threading
from typing import AnyStr


class ThreadLocalCapture:
    """Thread-aware sys.stdout patching / capturing"""

    def __init__(self, upstream):
        super().__init__()
        self._upstream = upstream
        self._redirected = {}

    def start(self):
        thread_id = threading.get_ident()
        buffer = io.StringIO()
        self._redirected[thread_id] = buffer
        return buffer

    def end(self):
        thread_id = threading.get_ident()
        buffer = self._redirected[thread_id]
        del self._redirected[thread_id]
        return buffer

    @property
    def _current(self):
        thread_id = threading.get_ident()
        return self._redirected.get(thread_id, self._upstream)

    @property
    def name(self) -> str:
        return self._upstream.name

    def fileno(self) -> int:
        return self._upstream.fileno()

    def flush(self) -> None:
        self._current.flush()

    def isatty(self) -> bool:
        return self._upstream.isatty()

    def readable(self) -> bool:
        return self._upstream.readable()

    def seekable(self) -> bool:
        return self._upstream.seekable()

    def writable(self) -> bool:
        return self._upstream.writable()

    def write(self, s: AnyStr) -> int:
        return self._current.write(s)

    def writelines(self, lines: list[AnyStr]) -> None:
        return self._current.writelines(lines)

    def __enter__(self) -> io.StringIO:
        return self.start()

    def __exit__(self, type, value, traceback) -> None:  # noqa: A002
        self.end()
