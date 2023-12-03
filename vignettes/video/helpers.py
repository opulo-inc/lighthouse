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
