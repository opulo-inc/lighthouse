# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from aiohttp import web, web_ws

from glimmer.common.web import AbstractHandler
from glimmer.common.web.websocket import ConnectionManager

from .messages import Notification, Request, Response
from .router import Router


def setup_ws_jsonrpc(app: web.Application, path: str = "/rpc") -> WSJSONRPCPlugin:
    plugin = WSJSONRPCPlugin()
    plugin.setup(app, path)
    return plugin


@dataclass(repr=False, slots=True)
class WSJSONRPCPlugin:
    """Plugin for aiohttp that manages incoming WebSocket connections and wires
    them up to JSON-RPC."""

    router: Router = field(default_factory=Router)
    connections: ConnectionManager[WSJSONRPCHandler] = field(init=False, default_factory=ConnectionManager)

    def setup(self, app: web.Application, path: str = "/rpc"):
        self.connections.setup_app(app)
        app.add_routes(
            [
                web.get(path, self.handle),
            ]
        )

    async def handle(self, request: web.Request):
        connection = self.connections.create(
            request=request,
            handler=WSJSONRPCHandler(self.router),
        )
        return await connection.handle()

    async def notify(self, req: Request | Notification):
        if self.connections.is_closed():
            return

        for connection in self.connections.connections:
            connection.handler.send(req)


class WSJSONRPCHandler(AbstractHandler):
    """Bridge between a single WebSocket connection and JSON-RPC.

    Handles incoming JSON-RPC requests from a WebSocket connection and
    passes them on to the Router, and handles sending responses back to the
    client over WebSocket.
    """

    def __init__(self, router: Router):
        super().__init__()
        self.router = router

    @override
    async def on_message(self, msg: str):
        resp = await self.router.dispatch(msg)

        if resp is not None:
            self.send(resp)

    @override
    async def on_error(self, exc: Exception):
        pass

    @override
    async def on_close(self):
        pass

    def send(self, msg: Response | Request | Notification):
        super().send_str(msg.encode_or_raise())


def create_ws_jsonrpc_handler(connection_mananger: ConnectionManager, router: Router):
    """Shortcut helper for creating a aiohttp Web request handler that creates a JSON-RPC websocket connection."""

    async def handler(request: web.Request) -> web_ws.WebSocketResponse:
        conn = connection_mananger.create(
            request=request,
            handler=WSJSONRPCHandler(router),
        )
        return await conn.handle()

    return handler
