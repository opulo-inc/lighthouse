# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Proof-of-concept implement of debug.opulo.io using Glimmer.

debug.opulo.io is a nifty little site that uses WebSerial to talk to Lumen
machines directly with GCODE so that users can test various aspects of their
machine. This proof of concept replicates the features of that site, but with
Glimmer sitting in-between. It's considerably more complicated because of that,
but it's a good way to put Glimmer's fundamental RPC and machine communication
code through its paces.


To run:

    cd ./vignettes
    hatch run debug_app
"""

import asyncio
import functools
import importlib.resources
import time

from aiohttp import web

from vignettes.common import AsyncLoopThread, WebAppRunner, log
from vignettes.control.machine.manager import MachineManager
from vignettes.rpc.rpc import jsonrpc
from vignettes.rpc.rpc.websocket import WebSocketConnection

FILES = importlib.resources.files()


class Glimmer:
    """This is the main stateful application class- the 'God' class.

    This is responsible for creating and managing the various threads and
    services required to operate Glimmer. Think of it as a beefed up main()
    function
    """

    def __init__(self):
        self._rpc_dispatcher = jsonrpc.Dispatcher()
        self._init_machine()
        self._init_rpc_services()
        self._init_web_application()

    def _init_machine(self):
        self._machine_manager = MachineManager()

    def _init_rpc_services(self):
        self._glimmer_rpc_service = GlimmerRPCService(self)
        self._rpc_dispatcher.register("glimmer.hello", self._glimmer_rpc_service.hello)
        self._machine_rpc_service = MachineRPCService(self)
        self._rpc_dispatcher.register("machine.connect", self._machine_rpc_service.connect)
        self._rpc_dispatcher.register("machine.firmware_info", self._machine_rpc_service.firwmare_info)
        self._rpc_dispatcher.register("machine.report_position", self._machine_rpc_service.report_position)

    def _init_web_application(self):
        self._web_app = GlimmerWebApp(self._rpc_dispatcher)
        self._web_app_thread = AsyncLoopThread(
            main=WebAppRunner(
                self._web_app.app,
                name="web app",
            ),
            name="web-app",
        )

    def start(self):
        self._start_threads()

    def _start_threads(self):
        self._machine_manager.start()
        self._web_app_thread.start()

    def stop(self):
        self._stop_threads()

    def _stop_threads(self):
        self._machine_manager.stop()
        self._web_app_thread.stop()

    @property
    def machine(self):
        return self._machine_manager.machine

    def start_machine_connection(self, serial_port_name: str):
        promise = self._machine_manager.connect(serial_port_name=serial_port_name)
        promise.result()


class GlimmerRPCService:
    """A very basic RPC service that just gives information about Glimmer"""

    def __init__(self, glimmer: Glimmer):
        self.glimmer = glimmer

    async def hello(self):
        return "hi!"


class MachineRPCService:
    """An RPC service that allow communicating with the machine, via Glimmer's
    MachineManager."""

    def __init__(self, glimmer: Glimmer):
        self.glimmer = glimmer

    async def connect(self, port: str):
        self.glimmer.start_machine_connection(port)
        return "ok"

    async def firwmare_info(self):
        result = await self.glimmer.machine.get_firmware_info.promise()
        return result

    async def report_position(self):
        result = await self.glimmer.machine.get_machine_position.promise()
        return result


class GlimmerWebApp:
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
    glimmer = Glimmer()

    log("Starting Glimmer...")
    glimmer.start()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        log("Interrupted")

    finally:
        log("Stopping Glimmer...")
        glimmer.stop()

    log("Okay, bye!")


if __name__ == "__main__":
    main()
