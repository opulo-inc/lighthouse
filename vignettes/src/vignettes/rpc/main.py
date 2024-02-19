# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Client/host RPC proof of concept.

This demonstrates basic communication between the browser client and Python host.
It uses JSON-RPC 2.0 over WebSockets, which allows for both RPC-style calls and
events.

The goal of the server-side interface is to make it easy to expose async
functions that can be invoked by the client. The goal of the client-side
interface is to make invoking server-side functions as straightforward and
transparent as possible, that is, it should look largely like making non-remote
function calls.


To run:

    cd ./vignettes
    hatch run rpc
"""

import datetime
import functools
import importlib.resources
import time
import typing

from aiohttp import web

from vignettes.common import AsyncLoopThread, WebAppRunner, log

from .rpc import jsonrpc
from .rpc.websocket import WebSocketConnection

FILES = importlib.resources.files()


class RPCService:
    """An example "Service" with methods that the client can call via RPC."""

    def __init__(self):
        pass

    def register(self, dispatcher: jsonrpc.Dispatcher):
        dispatcher.register("hello", self.hello)
        dispatcher.register("greet", self.greet)
        dispatcher.register("format_date", self.format_date)
        dispatcher.register("inspect", self.inspect)

    async def hello(self):
        return "hi!"

    async def greet(self, name: str, place: str):
        return f"Hello {name} from {place}!"

    async def format_date(self, year: int | None = None, month: int | None = None, day: int | None = None):
        date = datetime.date.today()  # noqa: DTZ011

        if year:
            date = date.replace(year=int(year))
        if month:
            date = date.replace(month=int(month))
        if day:
            date = date.replace(day=int(day))

        return date.strftime("%A, %B %e, %Y")

    async def inspect(self, obj: typing.Any):
        if isinstance(obj, str):
            return "This is a string"
        if isinstance(obj, int | float):
            return "This is a number"
        if isinstance(obj, dict):
            return "This is a dict"
        return type(obj)


class HostApp:
    """aiohttp server that handles serving the host RPC interface"""

    def __init__(self, dispatcher: jsonrpc.Dispatcher):
        self._connection_count = 0
        self.dispatcher = dispatcher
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
            handler=jsonrpc.JSONRPCWebSocketHandler(self.dispatcher),
        ).handle()


def main(*args):
    service = RPCService()
    dispatcher = jsonrpc.Dispatcher()
    service.register(dispatcher)

    host_app = HostApp(dispatcher)
    host_app_thread = AsyncLoopThread(
        main=WebAppRunner(
            host_app.app,
            name="host app",
        ),
        name="host app",
    )

    log("Starting host app...")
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
