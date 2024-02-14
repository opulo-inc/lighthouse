# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import functools
import importlib.resources
import time

from aiohttp import web

from vignettes.common import AsyncLoopThread, WebAppRunner, log

FILES = importlib.resources.files()


class HostApp:
    """aiohttp server that handles serving the host RPC interface"""

    def __init__(self):
        self.app = web.Application()
        self.app.add_routes(
            [
                web.post("/select-source", self.handle_select_source),
                web.get("/", functools.partial(self.handle_static, "static/index.html")),
                web.static("/static", str(FILES / "static")),
            ]
        )

    async def handle_static(self, path, request):
        return web.FileResponse(str(FILES / path))

    async def handle_select_source(self, request):
        return web.json_response(dict(preview_url=""))


def main(*args):
    log("starting host app...")
    host_app = HostApp()
    host_app_thread = AsyncLoopThread(main=WebAppRunner(host_app.app, name="host app"))
    host_app_thread.start()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        log("interrupted")

    finally:
        log("shutting down...")
        host_app_thread.stop()

    log("okay, bye!")


if __name__ == "__main__":
    main()
