# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""WebSockets helpers

This code takes a lot of cues from on HomeAssistant's approach, specifically
WebSocketHandler and ActiveConnection, though simplified since they aggressively
optimize for memory and performance since they have to deal with potentionally
hundreds of clients at once. Also note the difference in terminology - they
refer to the Handler as Connection and vice-versa.

See:
- https://github.com/home-assistant/core/blob/b3452dc3f3c41d9efee3c3cc63f6981fc5da3f5d/homeassistant/components/websocket_api/http.py
- https://github.com/home-assistant/core/blob/b3452dc3f3c41d9efee3c3cc63f6981fc5da3f5d/homeassistant/components/websocket_api/connection.py
"""

import asyncio
import contextlib
import functools

from aiohttp import WSMessage, WSMsgType, web

from glimmer.base.color import hsvf_to_hex
from glimmer.base.log import log


class WebSocketHandler:
    """
    Base class for handling incoming messages from a WebSocket connection as
    well as providing means to send messages back to the client.

    This is intentionally modeled after the WebSocket() Web API.

    See:
    - https://developer.mozilla.org/en-US/docs/Web/API/WebSocket
    """

    connection: "WebSocketConnection | None" = None

    async def on_open(self, connection: "WebSocketConnection"):
        self.connection = connection

    async def on_message(self, msg: str):
        pass

    async def on_close(self):
        pass

    async def on_error(self, exc: Exception):
        pass

    def send_str(self, msg):
        assert self.connection
        self.connection.send(msg)


class WebSocketConnection:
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

    __slots__ = ("id", "request", "handler", "_send_queue", "_socket", "_sender_task", "__dict__")

    def __init__(self, connection_id: int, request: web.Request, handler: WebSocketHandler):
        super().__init__()
        self.id: int = connection_id
        self.request: web.Request = request
        self.handler: WebSocketHandler = handler
        self._send_queue: asyncio.Queue = asyncio.Queue()
        self._socket: web.WebSocketResponse | None = None
        self._sender_task: asyncio.Task | None = None

    def _dispose(self):
        # Drop references to resources to avoid garbage collection cycles
        self.request = None  # type: ignore
        self.handler = None  # type: ignore
        self._send_queue = None  # type: ignore
        self._sender_task = None
        self._socket = None

    @functools.cached_property
    def peer(self):
        assert self.request.transport is not None
        peername = self.request.transport.get_extra_info("peername")
        return f"{peername[0]}:{peername[1]}"

    @functools.cached_property
    def color(self):
        return hsvf_to_hex(self.id / 16)

    @functools.cached_property
    def log_prefix(self):
        return f"[{self.color}]{self.id}[/]"

    def send(self, msg: str):
        """Queues a message to be sent to the client. Returns immediately."""
        if self._socket is None or self._socket.closed:
            log(f"{self.log_prefix} 🞷 Message not queued, connection closed")
            return

        self._send_queue.put_nowait(msg)

    async def handle(self) -> web.WebSocketResponse:
        """Called by an aiohttp Application to serve a WebSocket connection"""
        pre = self.log_prefix
        req = self.request
        sock = self._socket = web.WebSocketResponse()

        try:
            async with asyncio.timeout(10):
                _ = await sock.prepare(req)
        except TimeoutError:
            log(f"{pre} 🞷 Timeout preparing connection from {self.peer}")
            return sock

        log(f"{pre} 🞷 Connection from {self.peer} established")

        async with asyncio.TaskGroup() as tg:
            try:
                self._sender_task = tg.create_task(self._sender())
                await self.handler.on_open(self)
                await self._receiver(tg=tg)

            except asyncio.CancelledError:
                log(f"{pre} 🞷 Cancelled")
                raise

            except Exception as exc:  # noqa: BLE001
                log(f"{pre} 🞷 Unexpected error {exc}")
                await self.handler.on_error(exc)

            finally:
                try:
                    log(f"{pre} 🞷 Closing connection")

                    await asyncio.shield(self.handler.on_close())

                    _ = await sock.close()
                    await self._stop_sender()
                finally:
                    self._dispose()
                    log(f"{pre} 🞷 Closed")

        return sock

    async def _receiver(self, tg: asyncio.TaskGroup):
        """Coroutine to handle receiving messages from the client"""
        pre = self.log_prefix
        sock = self._socket

        if sock is None:
            return

        async def relay_msg(msg: WSMessage):
            try:
                await self.handler.on_message(msg.data)
            except Exception as exc:  # noqa: BLE001
                log(f"{self.log_prefix} 🞷 Unexpected error {exc}")
                try:
                    await self.handler.on_error(exc)
                finally:
                    if self._socket is not None:
                        _ = await self._socket.close()

        while not sock.closed:
            msg = await sock.receive()

            if msg.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.CLOSING):
                log(f"{pre} 🡰 Received close message")
                break

            if msg.type is WSMsgType.BINARY:
                log(f"{pre} 🡰 Received binary message, ignoring")
                continue

            if msg.type is not WSMsgType.TEXT:
                log(f"{pre} 🡰 Received non-text message {msg.type}, aborting")
                break

            log(f"{pre} 🡰 {msg.data}")

            _ = tg.create_task(relay_msg(msg))

    async def _sender(self):
        """Coroutine to handle sending queued messages to the client.

        This is started by handle() and runs concurrently with _receiver().
        """
        pre = self.log_prefix
        q = self._send_queue
        sock = self._socket

        if sock is None:
            return

        try:
            while not sock.closed:
                msg = await q.get()

                if msg is None:
                    return

                await sock.send_str(msg)
                log(f"{pre} 🡲 {msg}")

        except asyncio.CancelledError:
            log(f"{pre} 🞷 Cancelled")
            raise

        except (RuntimeError, ConnectionResetError) as exc:
            log(f"{pre} 🞷 Unexpected error: {exc}")

        finally:
            log(f"{pre} 🞷 Exited")

    async def _stop_sender(self):
        if self._sender_task is None:
            return

        # Place a single "None" on the send queue to wake the task if it's
        # currently blocked on queue.get(). If the queue is full, the task
        # can't be blocked on queue.get(), so it's not a issue here.
        with contextlib.suppress(asyncio.QueueFull):
            self._send_queue.put_nowait(None)

        await self._sender_task

        self._sender_task = None
