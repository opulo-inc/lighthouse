# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio

from aiohttp import web

from glimmer.common import logging


class WebAppRunner:
    """Helper to run a aiohttp webapp in its own contained task.

    Similar to aiohttp.web.run_app, but plays nicely with being put in a
    separate thread.
    """

    def __init__(self, app: web.Application, *, host="0.0.0.0", port=8080, name=None, idle=None):
        super().__init__()
        self.app = app
        self.host = host
        self.port = port
        self.idle = idle
        self.name = name if name else repr(app)
        self.ready = asyncio.Event()

    async def __call__(self):
        runner = web.AppRunner(self.app, handle_signals=False, shutdown_timeout=60)
        await runner.setup()

        try:
            site = web.TCPSite(runner, self.host, self.port)
            await site.start()

            logging.info(f"serving {self.name} on {site.name}")

            self.ready.set()

            while True:
                if self.idle is None:
                    await asyncio.sleep(3600)
                else:
                    await self.idle()

        except (asyncio.CancelledError, web.GracefulExit):
            logging.debug("serving task cancelled")

        finally:
            await runner.cleanup()
            self.ready.clear()
