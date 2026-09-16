# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common.events import Emitter
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import job, managed_images
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.datastore import create_datastore_stub
from glimmer.dogfood.common.store.singleton import MemoryStore

from . import mechanical_home
from . import model as m
from .machine import Machine, create_machine_stub
from .rpc import Preflight, create_controllers
from .service import IDatastore, Service


@pytest.fixture
def machine() -> Machine:
    return create_machine_stub()


@pytest.fixture
def datastore(example_job, image_saver: managed_images.WriterStub) -> IDatastore:
    return create_datastore_stub(
        IDatastore,
        preflight=MemoryStore(m.Preflight(job=example_job)),
        images=image_saver,
    )


@pytest.fixture
def service(
    machine: Machine,
    datastore: IDatastore,
    job_service: job.Service,
    calibration_service: calpkg.Service,
) -> Service:
    return Service(
        machine=machine,
        datastore=datastore,
        on_changed=Emitter(),
        on_done=Emitter(),
        job=job_service,
        calibration=calibration_service,
    )


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    async with rpc.create_test_client(create_controllers(service=service)) as client:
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
