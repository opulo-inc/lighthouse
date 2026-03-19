# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""WebSockets helpers

This code takes a lot of cues from on HomeAssistant's approach, specifically
WebSocketHandler and ActiveConnection, though simplified since they aggressively
optimize for memory and performance since they have to deal with potentionally
hundreds of clients at once.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import override

from aiohttp import WSCloseCode, WSMessage, web

from glimmer.common import colormaps, logging


@dataclass(repr=False, slots=True, kw_only=True)
class ConnectionManager:
    """Manages a set of connections to clients over WebSockets.

    This is mostly a basic wrapper over aiohttp's WebSocketResponse, but handles closing connections when the server
    shuts down, and provides some basic logging and connection tracking.
    """

    connection_count: int = field(init=False, default=0)
    is_closed: bool = field(init=False, default=False)

    _connections: set[Connection] = field(init=False, default_factory=set)
    _log: logging.Logger = field(init=False, default_factory=lambda: logging.named("ws"))

    def setup_app(self, app: web.Application):
        async def shutdown_websockets(app):
            await self.close()

        app.on_shutdown.append(shutdown_websockets)

    @contextlib.asynccontextmanager
    async def connect(self, request: web.Request) -> AsyncGenerator[Connection]:
        if self.is_closed:
            msg = "can't create a new websocket connection after close()"
            raise RuntimeError(msg)

        self.connection_count += 1

        response = web.WebSocketResponse()

        try:
            async with asyncio.timeout(10):
                await response.prepare(request)
        except TimeoutError:
            self._log.warning("timeout preparing connection")
            msg = "timeout preparing websocket connection"
            raise web.HTTPRequestTimeout(text=msg) from TimeoutError

        connection = Connection(
            id=self.connection_count,
            request=request,
            socket=response,
        )
        self._connections.add(connection)

        try:
            async with connection:
                yield connection

        finally:
            self._connections.remove(connection)

    @property
    def connections(self):
        return list(self._connections)

    async def close(self):
        self.is_closed = True
        connections = list(self._connections)
        logging.debug(f"closing {len(connections)} websocket connections")

        for conn in connections:
            await conn.socket.close(code=WSCloseCode.GOING_AWAY)


@dataclass(repr=False, slots=True, kw_only=True)
class Connection:
    """
    Manages a connection from a client over WebSockets.

    It has three important roles:
    - Listen for messages from the client and pass them along to host code
    - Queue messages from the host to send to the client
    - Handle connection errors

    The send queue is especially important for host code, since it allows the
    host to send messages without blocking in both async and thread-based code.

    This is intended to be generic and agnostic to the actual data exchanged-
    though it's used for RPC it could be used for other WebSocket stuff, like
    an event stream or pub/sub.
    """

    id: int
    request: web.Request
    socket: web.WebSocketResponse
    log_messages: bool = False

    peer: str = field(init=False, default="")
    _log: logging.Logger = field(init=False)

    def __post_init__(self):
        log_color = colormaps.wheel(self.id, step=15)

        def prefixer(record):
            record.message = f"[{log_color}]{self.id}[/] ● {record.message}"

        self._log = logging.named("websocket.connection").attach(prefixer)

        if self.request.transport is not None:
            peername = self.request.transport.get_extra_info("peername")
            self.peer = f"{peername[0]}:{peername[1]}"

    async def __aenter__(self):
        self._log.info(f"connection from {self.peer} established")

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self._log.debug("closing connection")
        await self.socket.close()
        self._log.info("connection closed")

    def __aiter__(self):
        return self

    async def __anext__(self) -> WSMessage:
        return await anext(self.socket)

    async def send_str(self, msg: str):
        try:
            await self.socket.send_str(msg)

            if self.log_messages:
                self._log.debug(msg[:100], icon="🡲")

        except ConnectionResetError:
            self._log.debug("remote connection closed, send dropped")

    @override
    def __hash__(self) -> int:
        return object.__hash__(self)
