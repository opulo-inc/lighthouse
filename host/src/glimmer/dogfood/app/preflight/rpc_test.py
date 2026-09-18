# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import job, managed_images, service_context
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common import store as storepkg

from . import mechanical_home
from . import model as m
from .machine import Machine, create_machine_stub
from .rpc import Preflight, create_controllers
from .service import Service


@pytest.fixture
def machine() -> Machine:
    return create_machine_stub()


@pytest.fixture
def service(
    example_job: job.Job,
    machine: Machine,
    job_service: job.Service,
    calibration_service: calpkg.Service,
    image_saver: managed_images.WriterStub,
) -> Service:
    return Service(
        store=storepkg.singleton.MemoryStore(m.Preflight(job=example_job)),
        machine=machine,
        job=job_service,
        calibration=calibration_service,
        images=image_saver,
    )


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    async with rpc.create_test_client(
        create_controllers(
            ctx=service_context.create_passthrough(service),
            ro_ctx=service_context.create_passthrough(service),
        )
    ) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("preflight.get", result_type=Preflight)

    assert check.current_step is not None
    assert check.outcome == m.Outcome.NOT_DONE
    assert check.is_done is False
    assert check.is_cancelled is False
    assert check.is_completed is False

    mech_home_check = await client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)

    assert mech_home_check is not None
