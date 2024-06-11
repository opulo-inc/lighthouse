# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time
from typing import override

from aiohttp import web

from glimmer.app.rpc.photon import PhotonService
from glimmer.app.rpc.project import ProjectService
from glimmer.app.subsystem import AbstractSubsystem
from glimmer.base import logging
from glimmer.base.aio.periodic import call_periodically
from glimmer.base.aio.runner_thread import RunnerThread
from glimmer.base.jsonrpc import JSONRPCHandler, Request, Router
from glimmer.base.web.runner import WebAppRunner
from glimmer.base.web.websocket import ConnectionManager

from .base import AbstractRPCServerContext, BaseRPCService
from .host import HostService
from .machine import MachineService

HEARTBEAT_INTERVAL = 30


class RPCServerContext(AbstractRPCServerContext):
    def __init__(self, ss: "RPCServerSubsystem"):
        super().__init__()
        self._ss = ss

    @property
    @override
    def router(self) -> Router:
        return self._ss.router

    @override
    def notify(self, req: Request) -> None:
        return self._ss.notify(req)


class RPCServerSubsystem(AbstractSubsystem):
    router: Router
    _manager: ConnectionManager[JSONRPCHandler]
    _http_app: web.Application
    _http_runner: WebAppRunner
    _http_thread: RunnerThread | None = None
    _services: list[BaseRPCService]

    def __init__(self):
        super().__init__()
        self.router = Router()
        self._manager = ConnectionManager()
        self._services = []

    async def _handle_connection(self, request: web.Request):
        conn = self._manager.create(
            request=request,
            handler=JSONRPCHandler(self.router),
        )
        return await conn.handle()

    @override
    def setup(self):
        self._http_app = web.Application()
        _ = self._http_app.add_routes(
            [
                web.get("/rpc", self._handle_connection),
            ]
        )

        self._http_runner = WebAppRunner(
            self._http_app,
            name="RPC",
        )

        async def _http_thread_fn():
            for service in self._services:
                await service.setup()
            await self._http_runner()

        self._http_thread = RunnerThread(
            _http_thread_fn,
            name="rpc-server",
        )

    def register_rpcs(self, subsystems):
        context = RPCServerContext(self)

        self._services = [
            HostService(context),
            MachineService(context, machine=subsystems.machine),
            PhotonService(context, machine=subsystems.machine),
            ProjectService(context, project_subsys=subsystems.project),
        ]

        for service in self._services:
            self.router.register_instance(service)

        logging.debug(f"available RPC methods: {", ".join(self.router.methods.keys())}")

    @override
    def start(self):
        assert self._http_thread is not None

        self._http_thread.start()

        async def wait_for_ready():
            return await self._http_runner.ready.wait()

        self._http_thread.run_in_loop(wait_for_ready())

        async def spawn_heartbeat():
            _ = call_periodically(HEARTBEAT_INTERVAL, self._notify_heartbeat)

        self._http_thread.run_in_loop(spawn_heartbeat())

    @override
    def stop(self):
        if self._http_thread and not self._http_thread.stopped:
            self._http_thread.run_in_loop(self._manager.close_all())
            self._http_thread.stop()

    @property
    @override
    def started(self) -> bool:
        return self._http_thread is not None and self._http_thread.is_alive

    @property
    @override
    def stopped(self) -> bool:
        return self._http_thread is not None and self._http_thread.stopped

    @property
    @override
    def error(self) -> Exception | None:
        if not self._http_thread:
            return None
        return self._http_thread.promise.error

    def notify(self, req: Request):
        if not self._http_thread:
            msg = "RPC subsystem is not running."
            raise RuntimeError(msg)

        # Note: although send() is non-blocking, it's not threadsafe, and rather than
        # creating a bunch of tasks for each send call, we create one task to handle
        # calling send on everything.
        _ = self._http_thread.run_in_loop_future(self._notify(req))

    async def _notify(self, req: Request):
        for conn in self._manager.connections:
            conn.handler.send(req)

    async def _notify_heartbeat(self):
        self.notify(Request(method="event.heartbeat", params=dict(ts=time.monotonic())))
