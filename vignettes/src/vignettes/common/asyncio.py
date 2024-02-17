# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import asyncio.subprocess
import threading
import weakref
from pathlib import Path

from .log import log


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


class ThreadsafeSignal:
    """Used to asynchronously notify other threads, similar to aiosignals, just
    threadsafe"""

    def __init__(self):
        self._listeners = set()
        self._lock = threading.Lock()

    def send(self, result=None):
        with self._lock:
            active_listeners = list(self._listeners)

        for listener in active_listeners:
            listener.send(result)

    def _add(self, *, loop=None):
        listener = _SignalListener(loop=loop)
        with self._lock:
            self._listeners.add(listener)
        return listener

    def _remove(self, listener):
        with self._lock:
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


class Process:
    """Wrapper around asyncio.subprocess to make things a little easier to manage"""

    _process: asyncio.subprocess.Process | None = None
    stdout = None
    stderr = None

    def __init__(self, program: str, args: list[str], *, stdout=None, stderr=None):
        self.program = program
        self.args = args
        self._stdout = stdout
        self._stderr = stderr

    async def start(self):
        assert self._process is None

        extra_log = ""
        if isinstance(self._stdout, Path):
            extra_log += f", stdout -> {self._stdout}"
            self._stdout = self._stdout.open("w")
        if isinstance(self._stderr, Path):
            extra_log += f", stderr -> {self._stderr}"
            self._stderr = self._stderr.open("w")

        self._process = await asyncio.create_subprocess_exec(
            self.program,
            *self.args,
            stdout=self._stdout,
            stderr=self._stderr,
        )

        log(f"started {self.program} ({self.pid}){extra_log}")

    async def run(self, *, input=None):  # noqa: A002
        if self._process is None:
            await self.start()

        assert self._process is not None

        try:
            self.stderr, self.stdout = await self._process.communicate(input=input)

        except asyncio.CancelledError:
            log(f"{self.program} ({self.pid}) cancelled")
            await self.stop()

        log(f"{self.program} ({self.pid}) complete, returncode={self._process.returncode}")

        return self._process.returncode

    @property
    def running(self):
        return self._process is not None and self._process.returncode is None

    @property
    def pid(self):
        return self._process.pid if self._process is not None else None

    @property
    def returncode(self):
        return self._process.returncode if self._process is not None else None

    async def stop(self, timeout=5):
        """
        Attempts to gracefully shut down the process before forcibly killing it.
        """
        if self._process is not None and self._process.returncode is None:
            try:
                async with asyncio.timeout(timeout):
                    self._process.terminate()
                    await self._process.communicate()
            except TimeoutError:
                log(f"{self.program} ({self.pid}) did not exit gracefully within {timeout}s, killing")
                self._process.kill()

        if self._stdout is not None and hasattr(self._stdout, "close"):
            self._stdout.close()
        if self._stderr is not None and hasattr(self._stderr, "close"):
            self._stderr.close()
