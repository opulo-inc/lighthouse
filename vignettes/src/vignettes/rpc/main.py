# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import functools
import importlib.resources
import time

from aiohttp import web

from vignettes.common import AsyncLoopThread, WebAppRunner, log

from .rpc import jsonrpc
from .rpc.websocket import WebSocketConnection, WebSocketHandler

FILES = importlib.resources.files()


class RPCService:
    def __init__(self):
        pass

    async def hello(self):
        return "hi!"


SERVICE = RPCService()
DISPATCHER = jsonrpc.Dispatcher()
DISPATCHER.register("hello", SERVICE.hello)


class RPCWebSocketHandler(WebSocketHandler):
    async def on_message(self, msg: str):
        req = jsonrpc.Request.decode(msg)

        if isinstance(req, jsonrpc.Response):
            self.send(req)
            return

        log(f"Got {req}")

        resp = await DISPATCHER.dispatch(req)

        if resp is not None:
            self.send(resp)

    def send(self, resp: jsonrpc.Response):
        super().send(resp.encode())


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
