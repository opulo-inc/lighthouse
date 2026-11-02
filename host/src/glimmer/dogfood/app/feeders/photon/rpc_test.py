# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app import job
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from . import IPhotonIO, Service
from . import service as s
from .rpc import Controller, PhotonFeedersList


@pytest_asyncio.fixture
async def client(job_service: job.Service, photonio_stub: IPhotonIO) -> AsyncGenerator[rpc.TestClient]:
    service = Service(job=job_service, io=photonio_stub)

    service.add(
        s.PhotonFeeder(
            name="feeder1",
        )
    )
    service.add(
        s.PhotonFeeder(
            name="feeder2",
        )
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
async def test_list(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    resp = await client.call("feeders.photon.list", result_type=PhotonFeedersList)
    assert resp.feeders
    generated_output.save(resp)
