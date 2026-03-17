# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app.managed_images.store import SupportsSaveImageStub
from glimmer.dogfood.common import datastore, rpc

from . import mechanical_home
from . import model as m
from .machine import Machine, create_machine_stub
from .rpc import Preflight, create_controllers
from .service import Service


@pytest.fixture
def machine() -> Machine:
    return create_machine_stub()


@pytest.fixture
def store(example_job) -> datastore.Memory:
    store = datastore.Memory()
    with store.writer(silent=True) as s:
        s.save(example_job)
        s.save(m.Preflight(job=example_job))

    return store


@pytest.fixture
def image_saver() -> SupportsSaveImageStub:
    return SupportsSaveImageStub()


@pytest.fixture
def service(
    machine: Machine,
    store: datastore.Memory,
    image_saver: SupportsSaveImageStub,
) -> Service:
    return Service(
        machine=machine,
        store=store,
        images=image_saver,
    )


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    async with rpc.create_test_client(create_controllers(create_service=lambda: service)) as client:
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
