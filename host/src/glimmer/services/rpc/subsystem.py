# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time
from typing import override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.periodic import call_periodically
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.jsonrpc import JSONRPCHandler, Request, Router
from glimmer.common.subsystem import AbstractSubsystem
from glimmer.common.web.runner import WebAppRunner
from glimmer.common.web.websocket import ConnectionManager

from .base import AbstractRPCServerContext, BaseRPCService

HEARTBEAT_INTERVAL = 30
log = logging.bind(prefix="rpc")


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
    context: RPCServerContext
    _manager: ConnectionManager[JSONRPCHandler]
    _http_app: web.Application
    _http_runner: WebAppRunner
    _http_thread: RunnerThread
    _services: list[BaseRPCService]

    def __init__(self):
        super().__init__()
        self.router = Router()
        self.context = RPCServerContext(self)
        self._manager = ConnectionManager()
        self._services = []
        self._http_app = web.Application()
        _ = self._http_app.add_routes(
            [
                web.get("/rpc", self._handle_connection),
            ]
        )
        self._http_runner = WebAppRunner(self._http_app, log=log)

        async def _http_thread_fn():
            for service in self._services:
                await service.setup()
            await self._http_runner()

        self._http_thread = RunnerThread(
            _http_thread_fn,
            name="rpc-server",
        )

    async def _handle_connection(self, request: web.Request):
        conn = self._manager.create(
            request=request,
            handler=JSONRPCHandler(self.router),
        )
        return await conn.handle()

    @override
    def setup(self):
        pass

    def register(self, *services: BaseRPCService):
        if self._http_thread.is_alive:
            log.warning("registered services after serving thread has started")

        self._services.extend(services)

        for service in services:
            self.router.register_instance(service)
            service.server = self.context

        log.debug(f"available methods: {", ".join(self.router.methods.keys())}")

    @override
    def start(self):
        if self._http_thread.is_alive:
            return

        self._http_thread.start()

        async def wait_for_ready():
            return await self._http_runner.ready.wait()

        self._http_thread.run_in_loop(wait_for_ready())

        async def spawn_heartbeat():
            _ = call_periodically(HEARTBEAT_INTERVAL, self._notify_heartbeat)

        self._http_thread.run_in_loop(spawn_heartbeat())

        log.debug("serving thread started")

    @override
    def stop(self):
        if self._http_thread.stopped:
            return

        self._http_thread.run_in_loop(self._manager.close_all())
        self._http_thread.stop()
        log.debug("serving thread stopped")

    @property
    @override
    def started(self) -> bool:
        return self._http_thread.is_alive

    @property
    @override
    def stopped(self) -> bool:
        return self._http_thread.stopped

    @property
    @override
    def error(self) -> Exception | None:
        return self._http_thread.promise.error

    def notify(self, req: Request):
        if not self._http_thread.is_alive:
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


def setup_subsystem(context):
    subsystem = RPCServerSubsystem()

    context.registry.register_value(RPCServerSubsystem, subsystem)
    context.on_start.connect(lambda *_: subsystem.start(), weak=False)
    context.on_stop.connect(lambda *_: subsystem.stop(), weak=False)

    return subsystem
