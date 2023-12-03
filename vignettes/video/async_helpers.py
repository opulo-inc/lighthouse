# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import threading
from typing import AnyStr
import weakref
import io

from helpers import log


class AsyncLoopThread:
    """A basic worker thread that handles running an asyncio loop."""

    def __init__(self, *, main=None, loop=None):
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

        log("start")

        self._main_task = self.loop.create_task(self._main(*self._args, **self._kwargs))

        asyncio.set_event_loop(self.loop)

        try:
            self.loop.run_until_complete(self._main_task)
        except asyncio.CancelledError:
            log("loop task cancelled")

        self.loop.run_until_complete(self.loop.shutdown_asyncgens())
        self.loop.close()

        log("exit")

    def start(self, *args, main=None, **kwargs):
        assert self.thread is None

        if main is not None:
            self._main = main

        assert self._main is not None
        self._args = args
        self._kwargs = kwargs

        self.thread = threading.Thread(target=self._thread_main)
        self.thread.start()

    def stop(self):
        assert self.thread is not None
        assert self._main_task is not None

        self.loop.call_soon_threadsafe(self._main_task.cancel)
        self.thread.join()
        self.thread = None
        self._main_task = None


class ThreadsafeSignal:
    """Used to asynchronously notify other threads, similar to aiosignals, just
    threadsafe"""

    def __init__(self):
        self._listeners = set()

    def send(self, result=None):
        for listener in self._listeners:
            listener.send(result)

    def _add(self, *, loop=None):
        listener = _SignalListener(loop=loop)
        self._listeners.add(listener)
        return listener

    def _remove(self, listener):
        self._listeners.remove(listener)

    async def events(self, *, loop=None):
        """Listens for events and yields them."""
        listener = self._add(loop=loop)

        try:
            while True:
                yield await listener
        finally:
            self._remove(listener)

    def listen(self, callback, *, loop):
        if loop is None:
            loop = asyncio.get_running_loop()

        assert loop is not None

        async def signal_watcher():
            async for res in self.events():
                callback(res)

        return asyncio.run_coroutine_threadsafe(signal_watcher(), loop)

    async def once(self, *, loop=None):
        """Waits for the signal to happen once"""
        listener = self._add(loop=loop)
        result = await listener
        self._remove(listener)
        return result


class _SignalListener:
    def __init__(self, *, loop: asyncio.AbstractEventLoop | None = None):
        if loop is None:
            loop = asyncio.get_running_loop()

        self._loop = weakref.ref(loop)
        self._event = asyncio.Event()
        self._result = None

    def send(self, result=None):
        loop = self._loop()
        if loop is not None:
            self._result = result
            loop.call_soon_threadsafe(self._event.set)

    async def wait(self):
        loop = self._loop()
        assert loop is not None
        assert asyncio.get_running_loop() is loop
        await self._event.wait()
        self._event.clear()
        return self._result

    def __await__(self):
        return self.wait().__await__()


class ThreadedRedirectStream:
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

    def __exit__(self, type, value, traceback) -> None:
        self.end()
