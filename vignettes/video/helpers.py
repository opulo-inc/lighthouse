# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import threading
import inspect

from aiohttp import web
import rich

ANIMALS = list(
    "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐽🐸🐵🐔🐧🐦🐤🪿🦆🦉🦇🦇🐺🐗🐴🦄🫎🐝🪱🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷️🕸️🦂🐢🐍🦎🦖🦕🐙🦑🪼🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🦭🐊🐅🐆🦓🦍🦧🦣🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🫏🐎🐖🐏🐑🦙🐐🦌🐕🐩🐈🐓🦃🦤🦚🦜🦢🦩🕊️🐇🦝🦨🦡🦫🦦🦥🐁🐀🐿️🦔🐉🐲"
)
ANIMALS_LEFT = []
THREAD_EMOJI = {}


def thread_emoji():
    """Cute little helper that assigns each thread a unique emoji."""
    if threading.current_thread() is threading.main_thread():
        return "⭐️"

    id = threading.get_native_id()

    if id not in THREAD_EMOJI:
        if not ANIMALS_LEFT:
            ANIMALS_LEFT[:] = reversed(ANIMALS)

        THREAD_EMOJI[id] = ANIMALS_LEFT.pop()

    return THREAD_EMOJI[id]


def log(*args, **kwargs):
    """print() wrapper to help with dev/debugging"""
    try:
        caller = (
            inspect.currentframe().f_back.f_code.co_qualname  # pyright: ignore [reportOptionalMemberAccess]
        )
        caller = caller.removesuffix(".__call__")
    except AttributeError:
        caller = "unknown"

    kwargs["flush"] = True
    return rich.print(f"{thread_emoji()} {caller}():", *args, **kwargs)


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


class WebAppRunner:
    """Helper to run a aiohttp webapp in its own contained task"""

    def __init__(self, app, *, host="0.0.0.0", port=8080, idle=None):
        self.app = app
        self.host = host
        self.port = port
        self.idle = idle

    async def __call__(self):
        runner = web.AppRunner(self.app, handle_signals=False)
        await runner.setup()

        try:
            site = web.TCPSite(runner, self.host, self.port, shutdown_timeout=1)
            await site.start()

            log(f"serving on {site.name}")

            while True:
                if self.idle is None:
                    await asyncio.sleep(3600)
                else:
                    await self.idle

        except asyncio.CancelledError:
            log("serving task cancelled")

        finally:
            await runner.cleanup()
            log("exit")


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


class BroadcastEvent:
    """asyncio helper for notifying multiple watchers that an event
    has occurred. A very simple pub/sub setup.

    Not thread safe"""

    def __init__(self):
        self._listeners = set()

    def set(self):
        for listener in self._listeners:
            listener.set()

    def listen(self):
        listener = BroadcastEventListener(self)
        self._listeners.add(listener)
        return listener

    def remove(self, listener):
        self._listeners.remove(listener)


class BroadcastEventListener:
    def __init__(self, broadcaster):
        self._broadcaster = broadcaster
        self._event = asyncio.Event()

    def set(self):
        self._event.set()

    async def wait(self):
        await self._event.wait()
        self._event.clear()

    def __await__(self):
        return self.wait().__await__()

    def remove(self):
        self._broadcaster.remove(self)
