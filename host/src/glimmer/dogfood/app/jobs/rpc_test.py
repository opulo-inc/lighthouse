# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app import service_context
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.collection import MemoryStore

from .rpc import Controller, JobList
from .service import Service


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[rpc.TestClient]:
    service = Service(
        store=MemoryStore(),
    )
    controller = Controller(
        ctx=service_context.create_passthrough(service),
        ro_ctx=service_context.create_passthrough(service),
    )

    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_basics(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    resp = await client.call("jobs.list", result_type=JobList)
    assert resp.items == []

    await client.call("jobs.create", dict(name="example-job"))

    resp = await client.call("jobs.list", result_type=JobList)
    assert resp.items == ["example-job"]

    await client.call("jobs.rename", dict(name="example-job", new_name="renamed-job"))

    resp = await client.call("jobs.list", result_type=JobList)
    assert resp.items == ["renamed-job"]

    await client.call("jobs.duplicate", dict(name="renamed-job", new_name="duplicated-job"))

    resp = await client.call("jobs.list", result_type=JobList)
    assert resp.items == ["renamed-job", "duplicated-job"]

    await client.call("jobs.delete", dict(name="renamed-job"))

    resp = await client.call("jobs.list", result_type=JobList)
    assert resp.items == ["duplicated-job"]
