# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import threading
import inspect

import rich


def log(*args, **kwargs):
    """print() wrapper to help with dev/debugging"""
    try:
        caller = (
            inspect.currentframe().f_back.f_code.co_qualname  # pyright: ignore [reportOptionalMemberAccess]
        )
    except AttributeError:
        caller = "unknown"

    kwargs["flush"] = True
    return rich.print(f"{caller}():", *args, **kwargs)


class AsyncLoopThread:
    """A basic worker thread that handles running an asyncio loop."""

    def __init__(self, loop=None):
        if loop is None:
            loop = asyncio.new_event_loop()
        self.loop = loop
        self.thread: threading.Thread | None = None
        self._main_task = None

    def _thread_main(self, main, *args):
        assert self.thread is not None

        log(f"enter {self.thread.ident}")

        self._main_task = self.loop.create_task(main(*args))

        asyncio.set_event_loop(self.loop)

        try:
            self.loop.run_until_complete(self._main_task)
        except asyncio.CancelledError:
            log(f"{self.thread.ident}: main task cancelled")

        self.loop.run_until_complete(self.loop.shutdown_asyncgens())
        self.loop.close()

        log(f"{self.thread.ident}: exit")

    def start(self, main, *args):
        assert self.thread is None
        self.thread = threading.Thread(target=self._thread_main, args=(main, *args))
        self.thread.start()

    def stop(self):
        assert self.thread is not None
        assert self._main_task is not None
        self.loop.call_soon_threadsafe(self._main_task.cancel)
        self.thread.join()
        self.thread = None
        self._main_task = None


class Notifier:
    """A small wrapper over asyncio.Condition to allow notifying from a
    separate thread."""

    def __init__(self, loop) -> None:
        self.loop = loop
        self._cond = asyncio.Condition()

    def notify(self) -> None:
        async def f() -> None:
            async with self._cond:
                self._cond.notify_all()

        asyncio.run_coroutine_threadsafe(f(), self.loop)

    __call__ = notify

    async def wait(self) -> bool:
        async with self._cond:
            return await self._cond.wait()


class WorkerThread:
    """Simple helper for running a function in a background thread"""

    def __init__(self, loop):
        self.thread = None
        self._loop = loop
        self._stop_event = threading.Event()

    def _thread_main(self):
        while not self._stop_event.is_set():
            self._loop()

    def start(self):
        assert self.thread is None
        self.thread = threading.Thread(target=self._thread_main)
        self.thread.start()

    def stop(self):
        assert self.thread is not None
        self._stop_event.set()
        self.thread.join()
        self.thread = None
