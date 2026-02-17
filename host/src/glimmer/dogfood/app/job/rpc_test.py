# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from .rpc import Controller, Job
from .service import Service
from .store import StoreStub


@pytest_asyncio.fixture
async def client(example_job_store: StoreStub) -> AsyncGenerator[rpc.TestClient]:
    service = Service(store=example_job_store)
    controller = Controller(create_service=lambda: service)
    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    job = await client.call("job.get", result_type=Job)
    assert job

    generated_output.save("example.json", job)


@pytest.mark.asyncio
async def test_change(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    await client.call("job.set_feeder_enabled", dict(feeder_name="photon:1", enabled=False))

    job = await client.call("job.get", result_type=Job)
    assert job.feeders[0].is_enabled is False

    # one for initial subscription, one for the change
    assert len(client.notifications) == 2
