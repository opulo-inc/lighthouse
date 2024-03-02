# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import threading

from glimmer.common.log import log


class AsyncLoopThread:
    """A basic worker thread that handles running an asyncio loop."""

    def __init__(self, *, name=None, main=None, loop=None):
        self.name = name
        if loop is None:
            loop = asyncio.new_event_loop()
        self.loop = loop
        self.thread: threading.Thread | None = None
        self._main = main
        self._args = None
        self._kwargs = None
        self._main_task = None

    def _thread_main(self, *args, **kwargs):
        assert self._main is not None
        assert self.thread is not None
        assert threading.current_thread() is self.thread

        log(f"{self.name} enter")

        self._main_task = self.loop.create_task(self._main(*self._args, **self._kwargs))

        asyncio.set_event_loop(self.loop)

        try:
            self.loop.run_until_complete(self._main_task)
        except asyncio.CancelledError:
            log("loop task cancelled")

        self.loop.run_until_complete(self.loop.shutdown_asyncgens())
        self.loop.close()

        log(f"{self.name} exit")

    def start(self, *args, main=None, **kwargs):
        assert self.thread is None

        if main is not None:
            self._main = main

        assert self._main is not None
        self._args = args
        self._kwargs = kwargs

        if self.name is None:
            self.name = repr(self._main)

        self.thread = threading.Thread(target=self._thread_main)
        self.thread.start()

    def stop(self):
        assert self.thread is not None
        assert self._main_task is not None

        self.loop.call_soon_threadsafe(self._main_task.cancel)
        self.thread.join()
        self.thread = None
        self._main_task = None
