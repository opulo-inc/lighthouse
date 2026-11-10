# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app import feeders, job, managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.flows import bottom_camera, mechanical_home, primary_nozzle, secondary_nozzle, visual_home
from glimmer.dogfood.common import rpc

from .machine import Machine, create_machine_stub
from .rpc import Wizard, setup
from .service import Flows, Service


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
        flows=Flows(
            mechanical_home=mechanical_home.Service(
                machine=machine.mechanical_home,
            ),
            visual_home=visual_home.Service(
                machine=machine.visual_home,
                settings=settings_service,
                images=image_saver,
            ),
            primary_nozzle=primary_nozzle.Service(
                machine=machine.primary_nozzle,
                settings=settings_service,
            ),
            secondary_nozzle=secondary_nozzle.Service(
                machine=machine.secondary_nozzle,
                settings=settings_service,
                images=image_saver,
            ),
            bottom_camera=bottom_camera.Service(
                machine=machine.bottom_camera,
                settings=settings_service,
                images=image_saver,
            ),
        ),
    )
    svc.start()
    return svc


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    rpcsvc = rpc.ServiceStub()
    setup(rpcsvc=rpcsvc, svc=service)
    rpcsvc.register(
        mechanical_home.rpc.Controller(
            rpcsvc=rpcsvc,
            svc=service.flows.mechanical_home,
        )
    )

    async with rpc.create_test_client(rpcsvc) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    wizard = await client.call("preflight.get", result_type=Wizard)

    assert wizard.state == "in_progress"
    assert wizard.current_step is not None
    assert wizard.outcome == "not_done"
    assert wizard.is_done is False
    assert wizard.is_cancelled is False
    assert wizard.is_completed is False

    flow = await client.call("flows.mechanical_home.get", result_type=mechanical_home.rpc.Flow)

    assert flow is not None
