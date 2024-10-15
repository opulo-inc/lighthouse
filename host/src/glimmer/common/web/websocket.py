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

import abc
import asyncio
import contextlib
import functools

from aiohttp import WSCloseCode, WSMessage, WSMsgType, web

from glimmer.common import logging
from glimmer.common.color import hsvf_to_hex


class AbstractHandler(abc.ABC):
    """
    Base class for handling incoming messages from a WebSocket connection as
    well as providing means to send messages back to the client.

    This is intentionally modeled after the WebSocket() Web API.

    See:
    - https://developer.mozilla.org/en-US/docs/Web/API/WebSocket
    """

    connection: "Connection | None" = None

    def send_str(self, msg):
        assert self.connection
        self.connection.send(msg)

    async def on_open(self, connection: "Connection"):
        self.connection = connection

    @abc.abstractmethod
    async def on_message(self, msg: str):
        raise NotImplementedError

    @abc.abstractmethod
    async def on_close(self):
        raise NotImplementedError

    @abc.abstractmethod
    async def on_error(self, exc: Exception):
        raise NotImplementedError


class Connection[T: AbstractHandler]:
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

    __slots__ = (
        "manager",
        "id",
        "request",
        "handler",
        "log_messages",
        "_send_queue",
        "_socket",
        "_sender_task",
        "_log",
        # Required for @cached_property
        "__dict__",
    )

    def __init__(
        self,
        manager: "ConnectionManager",
        connection_id: int,
        request: web.Request,
        handler: T,
        *,
        log_messages: bool = False,
    ):
        super().__init__()
        self.manager = manager
        self.id: int = connection_id
        self.request: web.Request = request
        self.handler: T = handler
        self._send_queue: asyncio.Queue = asyncio.Queue()
        self._socket: web.WebSocketResponse | None = None
        self._sender_task: asyncio.Task | None = None

        color = hsvf_to_hex(self.id / 16)
        self._log = logging.bind(prefix=f"ws [{color}]{self.id}[/]")
        self.log_messages = log_messages

    def __del__(self):
        # Typically this will already be removed from the manager, but it's
        # fine to call it again to be sure.
        with contextlib.suppress(AttributeError):
            self.manager.remove(self)

    async def close(self):
        if self._socket is not None:
            _ = await self._socket.close(code=WSCloseCode.GOING_AWAY)

    def _dispose(self):
        self.manager.remove(self)

        # Drop references to resources to avoid garbage collection cycles
        del self._log
        del self.manager
        del self.request
        del self.handler
        del self._send_queue
        self._sender_task = None
        self._socket = None

    @functools.cached_property
    def peer(self):
        assert self.request.transport is not None
        peername = self.request.transport.get_extra_info("peername")
        return f"{peername[0]}:{peername[1]}"

    def send(self, msg: str):
        """Queues a message to be sent to the client. Returns immediately."""
        if self._socket is None or self._socket.closed:
            self._log.debug("message not queued, connection closed")
            return

        self._send_queue.put_nowait(msg)

    async def handle(self) -> web.WebSocketResponse:
        """Called by an aiohttp Application to serve a WebSocket connection"""
        req = self.request
        sock = self._socket = web.WebSocketResponse()

        try:
            async with asyncio.timeout(10):
                _ = await sock.prepare(req)
        except TimeoutError:
            self._log.warning(f"timeout preparing connection from {self.peer}")
            return sock

        self._log.info(f"connection from {self.peer} established")

        async with asyncio.TaskGroup() as tg:
            try:
                self._sender_task = tg.create_task(self._sender())
                await self.handler.on_open(self)
                await self._receiver(tg=tg)

            except asyncio.CancelledError:
                self._log.debug("cancelled")
                raise

            except Exception as exc:  # noqa: BLE001
                self._log.exception("unexpected error")
                await self.handler.on_error(exc)

            finally:
                try:
                    self._log.debug("closing connection")

                    await asyncio.shield(self.handler.on_close())

                    _ = await sock.close()
                    await self._stop_sender()
                finally:
                    self._log.info("connection closed")
                    self._dispose()

        return sock

    async def _receiver(self, tg: asyncio.TaskGroup):
        """Coroutine to handle receiving messages from the client"""
        sock = self._socket
        log = self._log.bind(icon="🡰")

        if sock is None:
            return

        async def relay_msg(msg: WSMessage):
            try:
                await self.handler.on_message(msg.data)
            except Exception as exc:  # noqa: BLE001
                self._log.exception("unexpected error")
                try:
                    await self.handler.on_error(exc)
                finally:
                    await self.close()

        while not sock.closed:
            msg = await sock.receive()

            if msg.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.CLOSING):
                log.debug("received close message", icon="🡰")
                break

            if msg.type is WSMsgType.BINARY:
                log.warning("received binary message, ignoring")
                continue

            if msg.type is not WSMsgType.TEXT:
                log.warning("received non-text message {msg.type}, aborting")
                break

            if self.log_messages:
                log.debug(logging.shorten(f"{msg.data}"))

            _ = tg.create_task(relay_msg(msg))

    async def _sender(self):
        """Coroutine to handle sending queued messages to the client.

        This is started by handle() and runs concurrently with _receiver().
        """
        log = self._log.bind(icon="🡲")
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

                if self.log_messages:
                    log.debug(logging.shorten(msg))

        except asyncio.CancelledError:
            log.debug("cancelled")
            raise

        except ConnectionResetError:
            log.debug("remote connection closed")

        except RuntimeError:
            log.exception("unexpected error")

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


class ConnectionManager[T: AbstractHandler]:
    """Manages a set of connections to clients over WebSockets.

    Critically, this allows the application to track open connections, broadcast
    messages, and close connections properly during termination.
    """

    connection_count: int = 0
    _connections: set[Connection[T]]

    def __init__(self):
        super().__init__()
        self._connections = set()

    def create(self, request: web.Request, handler: T):
        self.connection_count += 1
        conn = Connection(
            self,
            connection_id=self.connection_count,
            request=request,
            handler=handler,
        )
        self.add(conn)
        return conn

    def add(self, conn):
        self._connections.add(conn)

    def remove(self, conn):
        self._connections.discard(conn)

    @property
    def connections(self):
        return list(self._connections)

    async def close_all(self):
        connections = list(self._connections)
        logging.debug(f"closing {len(connections)} websocket connections")
        for conn in connections:
            await conn.close()
