# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time
from typing import Any
from xmlrpc.client import boolean

from aiohttp import web

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.aio.periodic import call_periodically
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.jsonrpc import JSONRPCHandler, Request, Router
from glimmer.common.web.runner import WebAppRunner
from glimmer.common.web.websocket import ConnectionManager

HEARTBEAT_INTERVAL = 30
log = logging.bind(prefix="rpc")


class RPCServerSubsystem:
    router: Router
    _manager: ConnectionManager[JSONRPCHandler]
    _http_app: web.Application
    _http_runner: WebAppRunner
    _http_thread: RunnerThread
    _shutting_down: bool = False

    def __init__(self):
        super().__init__()
        self.router = Router()
        self._manager = ConnectionManager()
        self._http_app = web.Application()
        _ = self._http_app.add_routes(
            [
                web.get("/rpc", self._handle_connection),
            ]
        )
        self._http_runner = WebAppRunner(self._http_app, log=log)

        async def _http_thread_fn():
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

    def register(self, *groups: Any):
        if self._http_thread.is_alive:
            log.warning("registered RPC groups after serving thread has started")

        for group in groups:
            self.router.register_group(group)

        log.debug(f"available methods: {", ".join(self.router.methods.keys())}")

    def start(self):
        if self._http_thread.is_alive:
            return self._http_thread

        self._http_thread.start()

        async def wait_for_ready():
            _ = await self._http_runner.ready.wait()
            log.debug("serving thread started")

        self._http_thread.run_in_loop(wait_for_ready())

        async def spawn_heartbeat():
            _ = call_periodically(HEARTBEAT_INTERVAL, self._notify_heartbeat)

        self._http_thread.run_in_loop(spawn_heartbeat())

        return self._http_thread

    def stop(self):
        if self._http_thread.stopped:
            return

        self._shutting_down = True
        self._http_thread.run_in_loop(self._manager.close_all())
        self._http_thread.stop()
        log.debug("serving thread stopped")

    def notify(self, req: Request):
        # There's two separate error cases to handle here:
        # If the subsystem is shutting down because it's been asked to,
        # such as when the application terminates, just ignore the request.
        if self._shutting_down:
            return

        # However, if the subsystem is *not* shutting down but the thread isn't
        # running due to either a fatal error or not yet being started, then
        # raise an error.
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


def notify(req: Request):
    # TODO: This could be more decoupled by having it invoke a Signal and having the RPC server listen to that
    # event, but this is also fine.
    REGISTRY.get(RPCServerSubsystem).notify(req)


def setup_subsystem(context):
    from .host_rpc import HostRPC

    subsystem = RPCServerSubsystem()

    context.register_subsystem(RPCServerSubsystem, subsystem)
    context.register_rpc(HostRPC(subsystem))

    def handle_start(*_):
        thread = subsystem.start()
        context.register_thread(thread)

    context.on_start.connect(handle_start, weak=False)
    context.on_stop.connect(lambda *_: subsystem.stop(), weak=False)

    return subsystem
