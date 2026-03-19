# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import threading
from dataclasses import dataclass, field

from aiohttp import web
from loglady import Logger

from glimmer.common.aio.types import AsyncFunction


@dataclass(repr=False, slots=True, frozen=True, kw_only=True)
class WebAppRunner:
    """Helper to run a aiohttp webapp in its own contained task.

    Similar to aiohttp.web.run_app, but plays nicely with being put in a
    separate thread.
    """

    app: web.Application
    host: str = "0.0.0.0"
    port: int = 8080
    idle: AsyncFunction[[], None] | None = None
    log: Logger | None = None
    shutdown_timeout: float = 0.5

    async_ready: asyncio.Event = field(init=False, default_factory=asyncio.Event)
    sync_ready: threading.Event = field(init=False, default_factory=threading.Event)

    async def __call__(self):
        is_main_thread = threading.current_thread() == threading.main_thread()

        runner = web.AppRunner(
            self.app,
            handle_signals=is_main_thread,
            shutdown_timeout=self.shutdown_timeout,
            handler_cancellation=False,
        )

        await runner.setup()

        site = web.TCPSite(runner, self.host, self.port)
        stop_reason = None

        try:
            await site.start()

            if self.log:
                self.log.info(f"serving on {site.name}")

            self.async_ready.set()
            self.sync_ready.set()

            while True:
                if self.idle is None:
                    await asyncio.sleep(3600)
                else:
                    await self.idle()

        except (asyncio.CancelledError, web.GracefulExit):
            stop_reason = "cancelled"
            raise

        except Exception as err:
            if self.log:
                self.log.error(f"unexpected error while serving {site.name}", err=err)

            stop_reason = "exception"
            raise

        finally:
            if self.log:
                self.log.debug(f"stopping server on {site.name}, {stop_reason}")

            await site.stop()
            await runner.cleanup()
            self.async_ready.clear()
            self.sync_ready.clear()
