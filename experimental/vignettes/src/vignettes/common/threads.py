# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for managing threads"""

import io
import threading
from typing import AnyStr

from .log import log, thread_emoji


class WorkerThread:
    """Simple helper for running a function in a background thread"""

    def __init__(self, loop_fn, *, name=None, daemon=True, debug=False):
        self.name = name
        self.daemon = daemon
        self.debug = debug
        self.thread = None
        self._loop_fn = loop_fn
        self._stop_event = threading.Event()

        if self.name is None:
            self.name = repr(self._loop_fn)

    def _thread_main(self):
        assert self.thread is not None

        if self.debug:
            log(f"{self.name} enter")

        while not self._stop_event.is_set():
            self._loop_fn()

        if self.debug:
            log(f"{self.name} enter")

    def start(self):
        assert self.thread is None
        self.thread = threading.Thread(target=self._thread_main, daemon=self.daemon)
        self.thread.start()

    def stop(self):
        assert self.thread is not None
        self._stop_event.set()

        if self.debug:
            log(f"waiting for {self.emoji} to exit")

        self.thread.join()
        self.thread = None

    @property
    def emoji(self):
        assert self.thread is not None
        return thread_emoji(self.thread.native_id)


class ThreadedRedirectStream:
    """Thread-aware sys.stdout patching / capturing"""

    def __init__(self, upstream):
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
