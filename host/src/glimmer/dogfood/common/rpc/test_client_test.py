# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass

import pytest
import pytest_asyncio

from glimmer.common import lifespan
from glimmer.common.jsonrpc import RPCError
from glimmer.dogfood.common import web

from . import marks
from .service import Service
from .test_client import ServiceStub, TestClient, create_http_test_client, create_server_test_client, create_test_client


@marks.controller(prefix="example")
@dataclass()
class ExampleController:
    service: ServiceStub | Service

    @marks.method
    async def hello(self, name: str) -> str:
        return f"hello {name}"

    @marks.method
    async def raise_error(self):
        raise ValueError("oops")

    @marks.method
    def counts_to_three(self):
        for i in range(3):
            self.service.notify("count", i)


@pytest_asyncio.fixture(params=["simple", "server", "http"])
async def client(request: pytest.FixtureRequest) -> AsyncGenerator[TestClient]:
    strategy = request.param

    if strategy == "simple":
        async with create_test_client(ExampleController) as client:
            yield client
        return

    server = web.Server(port=34234)
    service = Service.create_with_server(server)

    with lifespan.enter(server, service):
        service.register(ExampleController(service))

        match strategy:
            case "server":
                async with create_server_test_client(server, service) as client:
                    yield client
            case "http":
                async with create_http_test_client(server, service) as client:
                    yield client
            case _:
                pytest.fail("invalid strategy")


@pytest.mark.asyncio
async def test_call_with_response(client: TestClient):
    response = await client.call_with_response("example.hello", dict(name="world"))
    assert response.result == "hello world"


@pytest.mark.asyncio
async def test_call(client: TestClient):
    reply = await client.call("example.hello", dict(name="world"), result_type=str)
    assert reply == "hello world"


@pytest.mark.asyncio
async def test_call_with_error(client: TestClient):
    # Note that for stub client, transparent exceptions are enabled, so we should get the real exception instead of an
    # RPC error.
    with pytest.raises((ValueError, RPCError), match="oops"):
        await client.call("example.raise_error", result_type=str)


@pytest.mark.asyncio
async def test_notifications(request, client: TestClient):
    # For server and http clients, the first notification should be for the MetaController's "meta" event,
    # because the `rpc.Service` registers the `MetaController` by default.

    await client.call("example.counts_to_three")

    notifs = client.notifications.of_name("count")

    assert len(notifs) == 3

    for n, notif in enumerate(notifs):
        assert notif.value == n
