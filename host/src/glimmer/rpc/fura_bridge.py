# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import functools
from collections.abc import Callable
from types import MappingProxyType
from typing import Any

from aiohttp import web

from glimmer.common import jsonrpc, logging, time_ext
from glimmer.common.aio.periodic import periodic
from glimmer.common.aio.tasks import cancel_and_wait
from glimmer.common.fura import AsyncWorkerContext, CommandHandler, Fura, IEventMiddleware, IWorkerContext
from glimmer.common.jsonrpc import Notification, Request, setup_ws_jsonrpc
from glimmer.common.jsonrpc.websocket import WSJSONRPCPlugin
from glimmer.common.web.runner import WebAppRunner

type Notify = Callable[[Request | Notification], None]

log = logging.bind(prefix="rpc")


def create_jsonrpc_webapp():
    app = web.Application()
    jsonrpc = setup_ws_jsonrpc(app)
    setup_heartbeat(app, jsonrpc.notify)
    runner = WebAppRunner(app, log=log)
    return app, jsonrpc, runner


def setup_heartbeat(app, notify, /, interval: int = 30):
    async def heartbeat():
        await notify(Notification.create(method="rpc.heartbeat", params=dict(ts=time_ext.time_ms())))

    async def heartbeat_ctx(app):
        task = asyncio.create_task(periodic(interval, heartbeat))
        yield
        await cancel_and_wait(task)

    app.cleanup_ctx.append(heartbeat_ctx)


def setup_jsonrpc_fura_bridge(*, fura: Fura, context: AsyncWorkerContext, jsonrpc: WSJSONRPCPlugin):
    """Sets up relaying between JSON-RPC and Fura.

    It maps JSON-RPC requests to Fura commands and relays Fura events as JSON-RPC notifications.
    """
    commands = fura.registered_commands()

    _setup_command_bridge(commands, context, jsonrpc.router)

    def notify_in_context(req: Request | Notification):
        if jsonrpc.connections.is_closed():
            return

        context.run_soon(jsonrpc.notify(req))

    middleware = _create_event_bridge_middleware(notify_in_context)
    fura.add_event_middleware(middleware)

    log.debug("bridge setup, available methods: ")
    for k, _ in sorted(jsonrpc.router.method_schemas.items()):
        log.debug(f" - {k}")


def _setup_command_bridge(
    commands: MappingProxyType[str, CommandHandler], context: IWorkerContext, router: jsonrpc.Router
):
    for name, func in commands.items():
        proxy = _create_command_relay(context, name, func)
        router.register_function(proxy, name)


def _create_command_relay(context: IWorkerContext, command_name: str, command_fn: Callable[..., Any]):
    @functools.wraps(command_fn)
    async def relay(*args, **kwargs):
        try:
            return await context.execute_command(command_name, *args, **kwargs)
        except Exception:
            log.exception(f"Exception occurred while executing command {command_name}")
            raise

    return relay


def _create_event_bridge_middleware(notify_fn: Notify) -> IEventMiddleware:
    def relay_middleware(name: str, args: tuple[Any], kwargs: dict[str, Any]):
        notify_fn(Notification.create(name, kwargs if kwargs else args))
        return name, args, kwargs

    return relay_middleware
