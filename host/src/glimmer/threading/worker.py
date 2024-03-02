# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading

from glimmer.common.log import log, thread_emoji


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
