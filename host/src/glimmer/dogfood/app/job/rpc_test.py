# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from .repository import IRepository
from .rpc import Job, setup
from .service import Service


@pytest.fixture
def client(example_job: IRepository) -> rpc.TestClient:
    rpc_service = rpc.TestService()
    service = Service(job=example_job)
    setup(
        rpc=rpc_service,
        repository=example_job,
        create_service=lambda: service,
    )
    return rpc.TestClient(rpc_service)


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    job = await client.call("job.get", result_type=Job)
    assert job

    generated_output.save("example.json", job)
