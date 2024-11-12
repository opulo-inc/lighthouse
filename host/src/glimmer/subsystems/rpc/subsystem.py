# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import functools
import time
from collections.abc import Callable
from typing import Any

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.periodic import periodic
from glimmer.common.fura import Fura, IServiceContext
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.common.fura.types import IEventMiddleware
from glimmer.common.jsonrpc import JSONRPCHandler, Request, Router
from glimmer.common.jsonrpc._method import MethodFnType
from glimmer.common.jsonrpc.messages import Notification
from glimmer.common.system_info import system_info
from glimmer.common.web.runner import WebAppRunner
from glimmer.common.web.websocket import ConnectionManager

HEARTBEAT_INTERVAL = 30
log = logging.bind(prefix="rpc")


def setup_subsystem(fura: Fura, context: IAsyncIOServiceContext):
    service = _RPCService()

    context.run_soon(service.run())

    context.register_command("host.system_info", lambda: system_info())
    context.register_command("rpc.methods", lambda: service.list_methods_schemas())

    def notify(req: Request) -> None:
        if not service.running:
            # Don't try to send notifications if the service has stopped.
            return

        _ = context.run_soon(service.notify(req))

    async def handle_start():
        # Note: this is done during the start event so that all other subsystems have been setup and their commands
        # can be discovered.
        _setup_fura_relays(fura=fura, context=context, notify=notify, add_method=service.add_method)

        log.debug("relay ready, available methods: ")
        for k, _ in sorted(service.list_methods_schemas().items()):
            log.debug(f" - {k}")

    context.listen("on_start", handle_start)


class _RPCService:
    _router: Router
    _connection_manager: ConnectionManager[JSONRPCHandler]
    _app: web.Application
    _runner: WebAppRunner

    running: bool

    def __init__(self):
        super().__init__()
        self._router = Router()
        self._connection_manager = ConnectionManager()
        self._app = web.Application()
        _ = self._app.add_routes(
            [
                web.get("/rpc", self._handle_rpc_connection),
            ]
        )
        self._runner = WebAppRunner(self._app, log=log)
        self.running = False

    def add_method(self, fn, name):
        self._router.register_function(fn, name)

    def list_methods_schemas(self):
        return {k: v.schema() for k, v in self._router.methods.items()}

    async def _handle_rpc_connection(self, request: web.Request):
        conn = self._connection_manager.create(
            request=request,
            handler=JSONRPCHandler(self._router),
        )
        return await conn.handle()

    async def run(self):
        self.running = True

        try:
            async with asyncio.TaskGroup() as tg:
                tg.create_task(self._runner())

                await self._runner.ready.wait()

                tg.create_task(periodic(HEARTBEAT_INTERVAL, self._heartbeat))

        finally:
            self.running = False
            await self._connection_manager.close_all()

    async def _heartbeat(self):
        await self.notify(Request(method="rpc.heartbeat", params=dict(ts=time.monotonic())))

    async def notify(self, req: Request):
        for conn in self._connection_manager.connections:
            conn.handler.send(req)


type _Notify = Callable[[Request], None]
type _AddMethod = Callable[[MethodFnType, str], None]


def _setup_fura_relays(*, fura: Fura, context: IServiceContext, notify: _Notify, add_method: _AddMethod):
    # This all handles relaying between Fura and the RPC system. It maps RPC requests to Fura commands and Fura events
    # to RPC notifications.
    commands = fura.registered_commands()
    _setup_fura_command_relays(commands, context, add_method)
    fura.add_event_middleware(_setup_fura_event_relay(notify))


def _setup_fura_command_relays(commands, context: IServiceContext, add_method: _AddMethod):
    for name, func in commands.items():
        proxy = _make_fura_command_relay(context, name, func)
        add_method(proxy, name)


def _make_fura_command_relay(context: IServiceContext, command_name: str, command_fn: Callable[..., Any]):
    @functools.wraps(command_fn)
    async def proxy(*args, **kwargs):
        return await context.execute_command(command_name, *args, **kwargs)

    return proxy


def _setup_fura_event_relay(notify: _Notify) -> IEventMiddleware:
    def relay_middleware(name: str, args: tuple[Any], kwargs: dict[str, Any]):
        notify(Notification(name, kwargs if kwargs else args))
        return name, args, kwargs

    return relay_middleware
