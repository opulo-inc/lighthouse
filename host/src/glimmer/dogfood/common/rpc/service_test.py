# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import contextlib
import json
import threading
import time

import aiohttp
import pytest

from glimmer.common import jsonrpc, lifespan
from glimmer.dogfood.common.web import Server

from . import marks
from .service import Service


@pytest.fixture
def server() -> Server:
    return Server(port=34234)


@pytest.fixture
def service(server: Server) -> Service:
    return Service.create_with_server(server)


def test_empty_lifespan(server: Server, service: Service):
    with lifespan.enter(server, service):
        pass


def test_wrap_sync_preserves_typeinfo(service: Service):
    def sync_fn(a: int, b: str) -> bool:
        return True

    wrapped = service.core.register_method(sync_fn)

    assert wrapped.name == "sync_fn"
    assert "a" in wrapped.model.model_fields
    assert "b" in wrapped.model.model_fields


async def fetch(session: aiohttp.ClientSession, id: int, method: str) -> jsonrpc.OkResponse:
    async with session.post("/rpc", data=jsonrpc.Request(id=id, method=method).encode()) as resp:
        text = await resp.text()
        decoded = jsonrpc.decode_response(text)

        if isinstance(decoded, jsonrpc.ErrResponse):
            raise decoded.as_exception()

        return decoded


@pytest.mark.asyncio
async def test_basic(server: Server, service: Service):
    def sync_fn() -> str:
        return "hello, world!"

    service.core.register_method(sync_fn)

    with lifespan.enter(server, service):
        async with aiohttp.ClientSession(base_url=server.url) as session:
            resp = await fetch(session, 1, "sync_fn")
            assert resp.result_as(str) == "hello, world!"


@pytest.mark.asyncio
async def test_concurrency(server: Server, service: Service):
    # This test checks that async requests can run concurrently with sync requests, and that sync requests must run
    # sequentially.
    entered_sync = threading.Event()
    entered_async = threading.Event()

    def sync_fn() -> str:
        entered_sync.set()
        assert entered_async.wait(5)
        return "ok"

    async def async_fn() -> str:
        assert entered_sync.wait(5)
        entered_async.set()
        return "ok"

    service.core.register_method(sync_fn, name="sync")
    service.core.register_method(async_fn, name="async")

    with lifespan.enter(server, service):
        async with aiohttp.ClientSession(base_url=server.url) as session:
            # NOTE: TaskGroup is used to ensure that the tasks get scheduled in the order created, as `as_completed`
            # can start the tasks in any order.
            async with asyncio.TaskGroup() as tg:
                ids = [
                    (await task).id
                    async for task in asyncio.as_completed(
                        (
                            tg.create_task(fetch(session, 1, "sync")),
                            tg.create_task(fetch(session, 2, "async")),
                            tg.create_task(fetch(session, 3, "sync")),
                        )
                    )
                ]

    assert ids == [2, 1, 3], "async request should complete before sync requests"


@pytest.mark.asyncio
async def test_busy(server: Server, service: Service):
    can_exit = threading.Event()

    def sync_method():
        time.sleep(0)
        can_exit.wait(5)

    with lifespan.enter(server, service):
        service.core.register_method(sync_method)

        async with aiohttp.ClientSession(base_url=server.url) as session:
            resp = await fetch(session, 1, "meta.get")
            status = resp.result_as(dict)
            assert status["busy"] is False

            sync_task = asyncio.create_task(fetch(session, 2, "sync_method"))
            await asyncio.sleep(0)  # yield to allow sync_method to start

            resp = await fetch(session, 3, "meta.get")
            status = resp.result_as(dict)
            assert status["busy"] is True

            can_exit.set()
            await sync_task

            resp = await fetch(session, 3, "meta.get")
            status = resp.result_as(dict)
            assert status["busy"] is False


@pytest.mark.asyncio
async def test_notifiers(server: Server, service: Service):

    @contextlib.contextmanager
    def event_one(notify):
        for i in range(3):
            notify(i)
        yield
        notify("done")

    @contextlib.contextmanager
    def event_two(notify):
        for i in range(2):
            notify(i)
        yield
        notify("done")

    service.core.register_notifier(event_one)
    service.core.register_notifier(event_two)

    with lifespan.enter(server, service):
        async with aiohttp.ClientSession(base_url=server.url) as session:
            async with session.ws_connect("/rpc/notifications") as ws:

                async def recv():
                    msg = await ws.receive()
                    assert msg.type == aiohttp.WSMsgType.TEXT
                    data = json.loads(msg.data)
                    return data["name"], data["value"]

                assert (await recv())[0] == "meta.changed"

                # While notifications within a single `@notifier` should show up in the order emitted, there's no
                # ordering guarantee between different notifiers. So we split it into two buckets before comparing.

                event_one_values = []
                event_two_values = []

                for _ in range(5):
                    name, value = await recv()

                    if name == "event_one":
                        event_one_values.append(value)
                    elif name == "event_two":
                        event_two_values.append(value)
                    else:
                        pytest.fail(f"unexpected event name: {name}")

                assert event_one_values == [0, 1, 2]
                assert event_two_values == [0, 1]


@pytest.mark.asyncio
async def test_sync_exception(server: Server, service: Service):
    def sync_fn():
        raise ValueError("oops")

    service.core.register_method(sync_fn)

    with lifespan.enter(server, service):
        async with aiohttp.ClientSession(base_url=server.url) as session:
            with pytest.raises(jsonrpc.RPCError) as exc_info:
                await fetch(session, 1, "sync_fn")

            assert exc_info.value.code == jsonrpc.ErrorCode.INTERNAL_ERROR
            assert exc_info.value.message == "ValueError: oops"


@pytest.mark.asyncio
async def test_register_with_prefix(server: Server, service: Service):

    @marks.controller(prefix="example")
    class ExampleController:
        @marks.method
        async def hello(self) -> str:
            return "hello"

    service.core.register(ExampleController())
    service.core.register(ExampleController(), prefix="prefixed")

    with lifespan.enter(server, service):
        async with aiohttp.ClientSession(base_url=server.url) as session:
            response = await fetch(session, 1, "example.hello")
            assert response.result == "hello"

            response = await fetch(session, 2, "prefixed.example.hello")
            assert response.result == "hello"
