# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Proof-of-concept implement of debug.opulo.io using Glimmer.

debug.opulo.io is a nifty little site that uses WebSerial to talk to Lumen
machines directly with G-code so that users can test various aspects of their
machine. This proof of concept replicates the features of that site, but with
Glimmer sitting in-between. It's considerably more complicated because of that,
but it's a good way to put Glimmer's fundamental RPC and machine communication
code through its paces.


To run:

    cd ./vignettes
    hatch run debug_app
"""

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
        self._machine_rpc_service = MachineRPCService(self)
        self._photon_rpc_service = PhotonRPCSevice(self)

        self._glimmer_rpc_service.register(self._rpc_dispatcher)
        self._machine_rpc_service.register(self._rpc_dispatcher)
        self._photon_rpc_service.register(self._rpc_dispatcher)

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

    @property
    def photon(self):
        return self._machine_manager.photon

    def start_machine_connection(self, serial_port_name: str):
        return self._machine_manager.connect(serial_port_name=serial_port_name)


class GlimmerRPCService:
    """A very basic RPC service that provides a "hello" function."""

    def __init__(self, glimmer: Glimmer):
        self.glimmer = glimmer

    def register(self, dispatcher: jsonrpc.Dispatcher):
        dispatcher.register("glimmer.hello", self.hello)

    async def hello(self):
        return "hi!"


class MachineRPCService:
    """An RPC service that allows communicating with the machine, via Glimmer's
    MachineManager."""

    def __init__(self, glimmer: Glimmer):
        self.glimmer = glimmer

    def register(self, dispatcher: jsonrpc.Dispatcher):
        dispatcher.register("machine.connect", self.connect)
        dispatcher.register("machine.firmware_info", self.firmware_info)
        dispatcher.register("machine.report_position", self.report_position)
        dispatcher.register("machine.home_axes", self.home_axes)
        dispatcher.register("machine.move_axes", self.move_axes)
        dispatcher.register("machine.enable_steppers", self.enable_steppers)
        dispatcher.register("machine.disable_steppers", self.disable_steppers)
        dispatcher.register("machine.enable_air_pump", self.enable_air_pump)
        dispatcher.register("machine.disable_air_pump", self.disable_air_pump)
        dispatcher.register("machine.enable_solenoid", self.enable_solenoid)
        dispatcher.register("machine.disable_solenoid", self.disable_solenoid)
        dispatcher.register("machine.read_vacuum", method=self.read_vacuum)
        dispatcher.register("machine.enable_leds", self.enable_leds)
        dispatcher.register("machine.disable_leds", self.disable_leds)
        dispatcher.register("machine.tmc_info", method=self.tmc_info)
        dispatcher.register("machine.gcode", method=self.gcode)

    @property
    def machine(self):
        return self.glimmer.machine

    async def connect(self, port: str):
        return await self.glimmer.start_machine_connection(port)

    async def firmware_info(self):
        return await self.machine.get_firmware_info.promise()

    async def report_position(self):
        return await self.machine.get_machine_position.promise()

    async def home_axes(self, *, x=False, y=False, z=False):
        return await self.machine.home.promise(x=x, y=y, z=z)

    async def move_axes(
        self,
        *,
        x: float | None = None,
        y: float | None = None,
        z: float | None = None,
        a: float | None = None,
        b: float | None = None,
        relative: bool = False,
    ):
        if relative:
            await self.machine.relative_positioning.promise()

        result = await self.machine.move.promise(x=x, y=y, z=z, a=a, b=b)

        if relative:
            await self.machine.absolute_positioning.promise()

        return result

    async def enable_steppers(self):
        return await self.machine.enable_steppers.promise()

    async def disable_steppers(self):
        return await self.machine.disable_steppers.promise()

    async def enable_air_pump(self, which: int):
        return await self.machine.enable_air_pump.promise(which=which)

    async def disable_air_pump(self, which: int):
        return await self.machine.disable_air_pump.promise(which=which)

    async def enable_solenoid(self, which: int):
        return await self.machine.enable_solenoid.promise(which=which)

    async def disable_solenoid(self, which: int):
        return await self.machine.disable_solenoid.promise(which=which)

    async def read_vacuum(self, which: int):
        return await self.machine.read_vacuum.promise(which=which)

    async def enable_leds(self):
        return await self.machine.enable_leds.promise()

    async def disable_leds(self):
        return await self.machine.disable_leds.promise()

    async def tmc_info(self):
        return await self.machine.tmc_info.promise()

    async def gcode(self, cmd):
        return await self.machine.send.promise(cmd, include_all=True)


class PhotonRPCSevice:
    """An RPC service that allows communicating with the feeders, via Glimmer's
    MachineManager."""

    def __init__(self, glimmer: Glimmer):
        self.glimmer = glimmer

    @property
    def photon(self):
        return self.glimmer.photon

    def register(self, dispatcher: jsonrpc.Dispatcher):
        dispatcher.register("photon.scan", self.scan)
        dispatcher.register("photon.get_uuid", self.get_uuid)
        dispatcher.register("photon.get_protocol_version", self.get_protocol_version)
        dispatcher.register("photon.initialize", self.initialize)
        dispatcher.register("photon.feed", self.feed)
        dispatcher.register("photon.feed_status", self.feed_status)
        dispatcher.register("photon.identify", self.identify)
        dispatcher.register("photon.get_address", self.get_address)
        dispatcher.register("photon.find_uninitialized", self.find_uninitialized)
        dispatcher.register("photon.program_floor_address", self.program_floor_address)

    async def scan(self):
        return await self.photon.scan.promise(1, 10)

    async def get_uuid(self, addr: int) -> str | None:
        return await self.photon.get_uuid.promise(addr)

    async def get_protocol_version(self, addr: int):
        return await self.photon.get_protocol_version.promise(addr)

    async def initialize(self, addr: int, uuid: str):
        return await self.photon.initialize.promise(addr, uuid)

    async def feed(self, addr: int, distance: int):
        return await self.photon.feed.promise(addr, distance)

    async def feed_status(self, addr: int):
        return await self.photon.feed_status.promise(addr)

    async def identify(self, uuid: str):
        return await self.photon.identify.promise(uuid)

    async def get_address(self, uuid: str):
        return await self.photon.get_address.promise(uuid)

    async def find_uninitialized(self):
        return await self.photon.find_uninitialized.promise()

    async def program_floor_address(self, uuid: str, addr: int):
        return await self.photon.program_floor_address.promise(uuid, addr)


class GlimmerWebApp:
    """The web app responsible for serving static files and handing off
    WebSocket connections to Glimmer's JSONRPCDispatcher."""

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
