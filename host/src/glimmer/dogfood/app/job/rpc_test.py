# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from .rpc import Job, setup
from .service import Service
from .store import StoreStub


@pytest.fixture
def client(example_job_store: StoreStub) -> rpc.TestClient:
    rpc_service = rpc.TestService()
    service = Service(store=example_job_store)
    setup(
        rpc=rpc_service,
        create_service=lambda: service,
        on_job_saved=example_job_store.on_job_saved.add_listener,
    )
    return rpc.TestClient(rpc_service)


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

    assert len(client.notifications) == 1
