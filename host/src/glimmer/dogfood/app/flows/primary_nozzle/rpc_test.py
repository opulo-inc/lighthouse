# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import settings
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from .machine import IMachine, create_machine_stub
from .model import StepOutcome
from .rpc import Controller, Flow
from .service import Service

REFERENCE_POSITION = Vec3(10, 20, 5)
INITIAL_OFFSET = Vec3(1, -1, 0)
INITIAL_POSITION = (REFERENCE_POSITION - INITIAL_OFFSET) + Vec3(0, 0, 5)


@pytest.fixture
def machine() -> IMachine:
    machine = create_machine_stub()
    return machine


@pytest_asyncio.fixture
async def client(
    machine: IMachine,
    settings_service: settings.Service,
) -> AsyncGenerator[rpc.TestClient]:
    settings = settings_service.simplified()
    settings.nominal_homing_fiducial_position = REFERENCE_POSITION.xy
    settings.workplane_z = REFERENCE_POSITION.z
    settings.left_nozzle_offset = INITIAL_OFFSET.xy
    settings_service.save_and_apply(settings)

    service = Service(
        machine=machine,
        settings=settings_service,
    )

    rpcsvc = rpc.ServiceStub()
    rpcsvc.register(Controller(rpcsvc=rpcsvc, svc=service))

    async with rpc.create_test_client(rpcsvc) as client:
        service.reset()
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("flows.primary_nozzle.get", result_type=Flow)
    assert isinstance(check, Flow)
    assert check.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
    settings_service: settings.Service,
):
    await client.call("flows.primary_nozzle.start", result_type=Flow)
    check = await client.call("flows.primary_nozzle.move_to_reference", result_type=Flow)

    assert check.state == "pending"
    assert check.reference_position == REFERENCE_POSITION
    assert check.initial_offset == INITIAL_OFFSET
    assert check.initial_position == INITIAL_POSITION
    assert pstub.method(machine.move_primary_nozzle_uncalibrated).last_call == pstub.call(INITIAL_POSITION)

    new_position = check.position + Vec3(3, 2, 1)
    expected_offset = REFERENCE_POSITION - new_position

    check = await client.call(
        "flows.primary_nozzle.adjust_position",
        dict(position=new_position),
        result_type=Flow,
    )

    assert check.state == "pending"
    assert check.position == new_position
    assert check.offset == expected_offset
    assert pstub.method(machine.move_primary_nozzle_uncalibrated).last_call == pstub.call(new_position)

    check = await client.call("flows.primary_nozzle.confirm", result_type=Flow)

    assert check.state == "done"
    assert check.outcome == StepOutcome.COMPLETED

    # Check calibration
    settings = settings_service.simplified()
    assert settings.left_nozzle_offset == expected_offset.xy
    assert settings.workplane_z == new_position.z

    # Check notifications
    notified = list(client.notifications.of_type(type=Flow))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "initial",
        "started",
        "moving_to_reference",
        # NOTE: Pending is notified thrice: once after moving to reference, once before adjusting position, and once after adjusting position
        "pending",
        "pending",
        "pending",
        "done",
    ]

    for check in notified:
        generated_output.save_numbered(check.state, check)
