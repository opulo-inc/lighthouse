# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app import feeders, job, managed_images, service_context
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import mechanical_home
from glimmer.dogfood.common import rpc

from .machine import Machine, create_machine_stub
from .rpc import Wizard, create_controllers
from .service import Service


@pytest.fixture
def machine() -> Machine:
    return create_machine_stub()


@pytest.fixture
def service(
    machine: Machine,
    job_service: job.Service,
    feeders_service: feeders.Service,
    settings_service: settingspkg.Service,
    image_saver: managed_images.WriterStub,
) -> Service:
    svc = Service(
        machine=machine,
        job=job_service,
        settings=settings_service,
        feeders=feeders_service,
        images=image_saver,
    )
    svc.start()
    return svc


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
    wizard = await client.call("get", result_type=Wizard)

    assert wizard.state == "in_progress"
    assert wizard.current_step is not None
    assert wizard.outcome == "not_done"
    assert wizard.is_done is False
    assert wizard.is_cancelled is False
    assert wizard.is_completed is False

    check = await client.call("mechanical_home.get", result_type=mechanical_home.rpc.Check)

    assert check is not None
