# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import functools
import importlib.resources
import json
import time

from aiohttp import WSMsgType, web

from vignettes.common import AsyncLoopThread, WebAppRunner, log
from vignettes.common.color import hsvf_to_hex

FILES = importlib.resources.files()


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
        return await ClientConnection(self._connection_count, request).handle()


class ClientConnection:
    def __init__(self, connection_id: int, request: web.Request):
        self.id = connection_id
        self.request = request

    @functools.cached_property
    def peer(self):
        assert self.request.transport
        peername = self.request.transport.get_extra_info("peername")
        return f"{peername[0]}:{peername[1]}"

    @functools.cached_property
    def color(self):
        return hsvf_to_hex(self.id / 100)

    @functools.cached_property
    def log_prefix(self):
        return f"[{self.color}]{self.id}[/]"

    async def handle(self) -> web.WebSocketResponse:
        pre = self.log_prefix
        req = self.request
        sock = self.socket = web.WebSocketResponse()

        try:
            async with asyncio.timeout(10):
                await sock.prepare(req)
        except TimeoutError:
            log(f"{pre} 🞷 Timeout preparing connection from {self.peer}")
            return sock

        log(f"{pre} 🞷 Connection from {self.peer} established")

        try:
            while not sock.closed:
                msg = await sock.receive()

                if msg.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.CLOSING):
                    break

                if msg.type is WSMsgType.BINARY:
                    log(f"{pre} 🡰 Received binary message, ignoring")
                    continue

                if msg.type is not WSMsgType.TEXT:
                    log(f"{pre} 🡰 Received non-text message {msg.type}, aborting")
                    break

                try:
                    cmd = json.loads(msg.data)
                except ValueError:
                    log(f"{pre} 🡰 Received invalid JSON: {msg.data}, aborting")
                    break

                log(f"{pre} 🡰 Received: {cmd}")

        except asyncio.CancelledError:
            log(f"{pre} 🞷 Connection from {self.peer} cancelled")
            raise

        except Exception as exc:  # noqa: BLE001
            log(f"{pre} 🞷 Unexpected error {exc}")

        finally:
            log(f"{pre} 🞷 Connection from {self.peer} closed")

        return sock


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
