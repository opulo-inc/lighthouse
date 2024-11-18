# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import time

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.periodic import periodic
from glimmer.common.fura import AsyncWorkerContext, Fura
from glimmer.common.jsonrpc import JSONRPCHandler, Request, Router
from glimmer.common.system_info import system_info
from glimmer.common.web.runner import WebAppRunner
from glimmer.common.web.websocket import ConnectionManager

from .bridge import setup_bridge

HEARTBEAT_INTERVAL = 30
log = logging.bind(prefix="rpc")


def setup_worker(fura: Fura, context: AsyncWorkerContext):
    manager = WebSocketRPCManager()

    context.run_soon(manager.run())

    context.register_command("host.system_info", lambda: system_info())
    context.register_command("rpc.methods", lambda: manager.list_methods_schemas())

    def notify(req: Request) -> None:
        context.run_soon(manager.notify(req))

    async def handle_start():
        # Note: this is done during the start event so that all other subsystems have been setup and their commands
        # can be discovered.
        setup_bridge(fura=fura, context=context, notify_fn=notify, add_method=manager.add_method)

        log.debug("bridge ready, available methods: ")
        for k, _ in sorted(manager.list_methods_schemas().items()):
            log.debug(f" - {k}")

    context.listen("on_start", handle_start)


class WebSocketRPCManager:
    router: Router
    connections: ConnectionManager[JSONRPCHandler]
    app: web.Application
    runner: WebAppRunner

    running: bool

    def __init__(self):
        super().__init__()
        self.router = Router()
        self.connections = ConnectionManager()
        self.app = web.Application()
        _ = self.app.add_routes(
            [
                web.get("/rpc", self._handle_rpc_connection),
            ]
        )
        self.runner = WebAppRunner(self.app, log=log)
        self.running = False

    def add_method(self, fn, name):
        self.router.register_function(fn, name)

    def list_methods_schemas(self):
        return {k: v.schema() for k, v in self.router.methods.items()}

    async def _handle_rpc_connection(self, request: web.Request):
        conn = self.connections.create(
            request=request,
            handler=JSONRPCHandler(self.router),
        )
        return await conn.handle()

    async def run(self):
        # TODO: It shouldn't be necessary for this class to create, run, and manage the WebAppRunner/web.Application,
        # it should be possible to have it do its cleanup tasks when the app exits.

        self.running = True

        try:
            async with asyncio.TaskGroup() as tg:
                tg.create_task(self.runner())

                await self.runner.ready.wait()

                tg.create_task(periodic(HEARTBEAT_INTERVAL, self._heartbeat))

        finally:
            self.running = False
            await self.connections.close_all()

    async def _heartbeat(self):
        await self.notify(Request(method="rpc.heartbeat", params=dict(ts=time.monotonic())))

    async def notify(self, req: Request):
        if not self.running:
            return

        for conn in self.connections.connections:
            conn.handler.send(req)
