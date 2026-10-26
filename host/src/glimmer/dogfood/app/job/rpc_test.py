# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.singleton import MemoryStore

from . import models as m
from .rpc import Controller, Job
from .service import Service


@pytest_asyncio.fixture
async def client(example_job: m.Job) -> AsyncGenerator[rpc.TestClient]:
    service = Service(
        store=MemoryStore(example_job),
    )

    rpc_service = rpc.ServiceStub()
    rpc_service.register(
        Controller(
            rpcsvc=rpc_service,
            svc=service,
        )
    )

    async with rpc.create_test_client(rpc_service) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    job = await client.call("job.get", result_type=Job)
    assert job

    generated_output.save(job)


@pytest.mark.asyncio
async def test_change(client: rpc.TestClient):
    await client.call("job.set_board_enabled", dict(board_name="ring-light", enabled=False))

    job = await client.call("job.get", result_type=Job)
    assert job.boards[0].is_enabled is False

    assert len(client.notifications) == 1
