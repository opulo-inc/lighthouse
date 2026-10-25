# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass, field

import aiohttp.web

from glimmer.common import logging
from glimmer.common.jsonrpc import sansio
from glimmer.common.web import websocket


@dataclass(repr=False, slots=True)
class WebsocketNotifications:
    """A simple websocket-based notification stream

    Adds a single websocket endpoint to the app that clients can connect to. The server will push notifications to all
    connected clients as they are emitted by the provided stream. Each client will create a new subscription to the
    stream, so they only receive notifications emitted after they connect. The stream is expected to be infinite, so
    the server will continuously push notifications to all connected clients.

    Note that this does incur repeated encoding costs for each client, but it's designed specifically for our use
    case of having a very small number of clients.
    """

    subscribe: Callable[[], AsyncGenerator[sansio.Notification | sansio.PreparedNotification]]

    connections: websocket.ConnectionManager = field(default_factory=websocket.ConnectionManager, init=False)

    def setup_app(self, app: aiohttp.web.Application, path: str = "/rpc/notifications"):
        self.connections.setup_app(app)
        app.add_routes(
            [
                aiohttp.web.get(path, self._handler),
            ]
        )

    async def _handler(self, request: aiohttp.web.Request):
        log = logging.named("jsonrpc.notifications")

        async with self.connections.connect(request) as connection:
            async with asyncio.TaskGroup() as tg:
                sender = tg.create_task(self._sender(connection))

                async for _ in connection:
                    pass

                log.info("client stopped sending messages, closing connection")

                sender.cancel()

            return connection.socket

    async def _sender(self, connection: websocket.Connection):
        log = logging.named("jsonrpc.notifications")
        async for notification in self.subscribe():
            match notification:
                case sansio.Notification() as msg:
                    prepared = msg.prepare()
                case sansio.PreparedNotification() as prepared:
                    pass

            log.debug(f"notifying {connection.id} of {prepared.original.name}")
            # TODO: Handle encode errors
            # TODO: Handle slow clients
            await connection.send_str(prepared.encoded)
