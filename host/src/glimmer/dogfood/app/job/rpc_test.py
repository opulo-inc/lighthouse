# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common.events import Emitter
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.datastore import create_datastore_stub
from glimmer.dogfood.common.store.singleton import MemoryStore

from . import models as m
from .rpc import Controller, Job
from .service import IDatastore, Service


@pytest.fixture
def datastore(example_job: m.Job) -> IDatastore:
    return create_datastore_stub(
        IDatastore,
        job=MemoryStore(example_job),
    )


@pytest_asyncio.fixture
async def client(datastore: IDatastore) -> AsyncGenerator[rpc.TestClient]:
    service = Service(
        datastore=datastore,
        on_changed=Emitter(),
    )
    controller = Controller(service=service)
    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    job = await client.call("job.get", result_type=Job)
    assert job

    generated_output.save(job)


@pytest.mark.asyncio
async def test_change(client: rpc.TestClient):
    await client.call("job.set_feeder_enabled", dict(feeder_name="photon:1", enabled=False))

    job = await client.call("job.get", result_type=Job)
    assert job.feeders[0].is_enabled is False

    # one for initial subscription, one for the change
    assert len(client.notifications) == 2
