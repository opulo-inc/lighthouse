# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any, override

import pytest
import pytest_asyncio
from aiohttp import ClientWebSocketResponse, test_utils, web

from glimmer.base.web import WebSocketConnection, WebSocketHandler


class StubHandler(WebSocketHandler):
    def __init__(self, on_msg_fn):
        super().__init__()
        self.on_msg_fn = on_msg_fn
        self.received_msgs = []
        self.errors = []
        self.errored = asyncio.Event()
        self.closed = asyncio.Event()

    @override
    async def on_message(self, msg: str):
        self.received_msgs.append(msg)
        await self.on_msg_fn(self, msg)

    @override
    async def on_error(self, exc: Exception):
        self.errors.append(exc)
        self.errored.set()

    @override
    async def on_close(self):
        self.closed.set()


class StubApp:
    def __init__(self, handler):
        super().__init__()
        self.connection_count = 0
        self.handler = handler
        self.app = web.Application()
        _ = self.app.add_routes(
            [
                web.get("/websocket", self.handle_websocket),
            ]
        )

    async def handle_websocket(self, request: web.Request):
        self.connection_count += 1
        return await WebSocketConnection(
            connection_id=self.connection_count,
            request=request,
            handler=self.handler,
        ).handle()


@pytest_asyncio.fixture()  # type: ignore
async def setup_ws(aiohttp_client):
    async def _(on_msg_fn):
        handler = StubHandler(on_msg_fn)
        app = StubApp(handler)
        client: test_utils.TestClient = await aiohttp_client(app.app)
        ws = await client.ws_connect("/websocket")

        return app, client, ws

    return _


type SetupWs = Callable[..., Coroutine[Any, Any, tuple[StubApp, test_utils.TestClient, ClientWebSocketResponse]]]


@pytest.mark.asyncio()
async def test_basic_echo(setup_ws: SetupWs):
    app, _, ws = await setup_ws(lambda self, msg: self.send_str(msg))

    _ = await ws.send_str("abc")
    resp = await ws.receive_str()
    assert resp == "abc"

    assert app.handler.received_msgs == ["abc"]


@pytest.mark.asyncio()
async def test_send_queue(setup_ws: SetupWs):
    async def on_msg(handler, msg):
        for n in range(100):
            handler.send_str(f"{n}")

    _, _, ws = await setup_ws(on_msg)

    _ = await ws.send_str("start")

    for n in range(100):
        resp = await ws.receive_str()
        assert resp == f"{n}"


@pytest.mark.asyncio()
async def test_exception_in_msg_handler(setup_ws: SetupWs):
    asyncio.get_event_loop().set_debug(True)

    async def on_msg(handler, msg):
        raise RuntimeError()

    app, _, ws = await setup_ws(on_msg)
    _ = await ws.send_str("start")

    assert await app.handler.errored.wait()
    assert len(app.handler.errors) == 1
    assert type(app.handler.errors[0]) == RuntimeError

    await asyncio.create_task(app.handler.closed.wait())


@pytest.mark.asyncio()
async def test_concurrent_msgs(setup_ws: SetupWs):
    # Checks that messages are handled concurrently- that is, each call to
    # handler.on_message is scheduled in its own task. This works by having the
    # first request take longer to complete than the second, so we should see
    # the responses in reverse order.
    first = True

    async def on_msg(handler, msg):
        nonlocal first

        if first:
            first = False
            await asyncio.sleep(0)
            handler.send_str("first")
        else:
            handler.send_str("second")

    app, _, ws = await setup_ws(on_msg)

    _ = await ws.send_str("first")
    _ = await ws.send_str("second")
    resp = await ws.receive_str()
    assert resp == "second"
    resp = await ws.receive_str()
    assert resp == "first"

    assert app.handler.received_msgs == ["first", "second"]
