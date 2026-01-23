# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from aiohttp import web

from glimmer.common.jsonrpc.sansio import Notification, Request
from glimmer.common.web import websocket

from .dispatcher import Dispatcher


@dataclass(repr=False, slots=True)
class Plugin:
    """Plugin for aiohttp that manages incoming WebSocket connections and wires them up to JSON-RPC."""

    dispatcher: Dispatcher
    connections: websocket.ConnectionManager[_WSHandler] = field(
        init=False, default_factory=websocket.ConnectionManager
    )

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
            handler=_WSHandler(self.dispatcher),
        )
        return await connection.handle()

    async def notify(self, req: Request | Notification):
        if self.connections.is_closed():
            return

        msg = req.encode()

        for connection in self.connections.connections:
            connection.handler.notify(msg)


class _WSHandler(websocket.AbstractHandler):
    """Bridge between a single WebSocket connection and JSON-RPC.

    Handles incoming JSON-RPC requests from a WebSocket connection and
    passes them on to the Router, and handles sending responses back to the
    client over WebSocket.
    """

    def __init__(self, dispatcher: Dispatcher):
        super().__init__()
        self.dispatcher = dispatcher

    @override
    async def on_message(self, msg: str):
        resp = await self.dispatcher.handle(msg)

        if resp is not None:
            self.send_str(resp)

    @override
    async def on_error(self, exc: Exception):
        pass

    @override
    async def on_close(self):
        pass

    def notify(self, msg: str):
        self.send_str(msg)
