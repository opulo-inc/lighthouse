# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

import pytest
import pytest_asyncio
from aiohttp import ClientWebSocketResponse, WSMessage, test_utils, web

from glimmer.common.aio.types import AsyncFunction

from .websocket import Connection, ConnectionManager

type OnMessage = Callable[[Connection, WSMessage], Awaitable[None]]


@dataclass(repr=False, slots=True)
class StubHandler:
    on_message: OnMessage | None = None
    received_msgs: list[WSMessage] = field(default_factory=list, init=False)

    async def __call__(self, connection: Connection):
        async for msg in connection:
            self.received_msgs.append(msg.data)
            if self.on_message:
                await self.on_message(connection, msg)


@dataclass(repr=False, slots=True)
class StubApp:
    handler: StubHandler = field(default_factory=StubHandler)
    connections: ConnectionManager = field(default_factory=ConnectionManager, init=False)
    app: web.Application = field(default_factory=web.Application, init=False)

    def __post_init__(self):
        _ = self.app.add_routes(
            [
                web.get("/websocket", self.handle_websocket),
            ]
        )

    async def handle_websocket(self, request: web.Request):
        async with self.connections.connect(request) as connection:
            await self.handler(connection)

        return connection.socket


type SetupWs = AsyncFunction[[OnMessage], tuple[StubApp, test_utils.TestClient, ClientWebSocketResponse]]


@pytest_asyncio.fixture()
async def setup_ws(aiohttp_client) -> SetupWs:
    async def _setup(on_msg_fn: OnMessage):
        handler = StubHandler(on_msg_fn)
        app = StubApp(handler)
        client: test_utils.TestClient = await aiohttp_client(app.app)

        ws = await client.ws_connect("/websocket")

        return app, client, ws

    return _setup


@pytest.mark.asyncio
async def test_basic_echo(setup_ws: SetupWs):
    async def on_msg(connection: Connection, msg: WSMessage):
        await connection.send_str(msg.data)

    app, _, ws = await setup_ws(on_msg)

    _ = await ws.send_str("abc")
    resp = await ws.receive_str()
    assert resp == "abc"

    assert app.handler.received_msgs == ["abc"]


@pytest.mark.asyncio
async def test_send_queue(setup_ws: SetupWs):
    async def on_msg(connection: Connection, msg: WSMessage):
        for n in range(100):
            await connection.send_str(f"{n}")

    _, _, ws = await setup_ws(on_msg)

    _ = await ws.send_str("start")

    for n in range(100):
        resp = await ws.receive_str()
        assert resp == f"{n}"

    _ = await ws.close()


@pytest.mark.asyncio
async def test_exception_in_msg_handler(setup_ws: SetupWs):
    asyncio.get_event_loop().set_debug(True)

    async def on_msg(connection, msg):
        raise RuntimeError()

    _, _, ws = await setup_ws(on_msg)
    _ = await ws.send_str("start")

    assert (await ws.receive()).type == web.WSMsgType.CLOSE
