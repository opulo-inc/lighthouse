# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import contextlib
import functools
import importlib.resources
import json
import time

from aiohttp import WSMsgType, web

from vignettes.common import AsyncLoopThread, WebAppRunner, log

from .rpc.websocket import JSONWebSocketHandler, WebSocketConnection

FILES = importlib.resources.files()


class RPCWebSocketHandler(JSONWebSocketHandler):
    async def on_message(self, msg: str):
        cmd = await super().on_message(msg)
        log(f"Got command: {cmd}")
        self.send({"hello": "world"})


class HostApp:
    """aiohttp server that handles serving the host RPC interface"""

    def __init__(self):
        self._connection_count = 0
        self.app = web.Application()
        self.app.add_routes(
            [
                web.get("/", functools.partial(self.handle_static, "static/index.html")),
                web.static("/static", str(FILES / "static")),
                web.get("/websocket", self.handle_websocket),
            ]
        )

    async def handle_static(self, path, request):
        return web.FileResponse(str(FILES / path))

    async def handle_websocket(self, request: web.Request):
        self._connection_count += 1
        return await WebSocketConnection(
            connection_id=self._connection_count,
            request=request,
            handler=RPCWebSocketHandler(),
        ).handle()


def main(*args):
    log("Starting host app...")
    host_app = HostApp()
    host_app_thread = AsyncLoopThread(
        main=WebAppRunner(
            host_app.app,
            name="host app",
        )
    )
    host_app_thread.start()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        log("Interrupted")

    finally:
        log("Shutting down...")
        host_app_thread.stop()

    log("Okay, bye!")


if __name__ == "__main__":
    main()
