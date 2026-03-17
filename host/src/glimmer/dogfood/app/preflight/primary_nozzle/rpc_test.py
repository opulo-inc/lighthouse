# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator, Callable

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.calibration.model import Calibration
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.preflight.check import Outcome
from glimmer.dogfood.common import datastore, rpc

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, Controller
from .service import Service

REFERENCE_POSITION = Vec3(10, 20, 5)
INITIAL_OFFSET = Vec3(1, -1, 0)
INITIAL_POSITION = REFERENCE_POSITION - INITIAL_OFFSET


@pytest.fixture
def machine() -> IMachine:
    machine = create_machine_stub()
    return machine


@pytest.fixture
def store() -> datastore.Memory:
    store = datastore.Memory()
    with store.writer(silent=True) as s:
        s.save(model.Check())
        s.save(
            Calibration(
                nominal_visual_home_position=REFERENCE_POSITION.xy,
                workplane_z=REFERENCE_POSITION.z,
                primary_nozzle_offset=INITIAL_OFFSET,
            )
        )
    return store


@pytest.fixture
def create_service(machine: IMachine, store: datastore.Memory) -> Callable[[], Service]:
    def factory():
        return Service(machine=machine, store=store)

    return factory


@pytest_asyncio.fixture
async def client(create_service: Callable[[], Service]) -> AsyncGenerator[rpc.TestClient]:
    controller = Controller(create_service=create_service)
    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("preflight.primary_nozzle.get", result_type=Check)
    assert isinstance(check, Check)
    assert check.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    store: datastore.Memory,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    await client.call("preflight.primary_nozzle.start", result_type=Check)
    check = await client.call("preflight.primary_nozzle.move_to_reference", result_type=Check)

    assert check.state == "pending"
    assert check.reference_position == REFERENCE_POSITION
    assert check.initial_offset == INITIAL_OFFSET
    assert check.initial_position == INITIAL_POSITION
    assert pstub.method(machine.move_primary_nozzle_uncalibrated).last_call == pstub.call(INITIAL_POSITION)

    new_position = check.position + Vec3(3, 2, 1)
    expected_offset = REFERENCE_POSITION - new_position

    check = await client.call(
        "preflight.primary_nozzle.adjust_position",
        dict(position=new_position),
        result_type=Check,
    )

    assert check.state == "pending"
    assert check.position == new_position
    assert check.offset == expected_offset
    assert pstub.method(machine.move_primary_nozzle_uncalibrated).last_call == pstub.call(new_position)

    check = await client.call("preflight.primary_nozzle.confirm", result_type=Check)

    assert check.state == "done"
    assert check.is_done is True
    assert check.outcome == Outcome.COMPLETED

    # Check calibration
    calibration = store.get(Calibration)
    assert calibration.primary_nozzle_offset == expected_offset

    # Check notifications
    notified = list(client.notifications.of_type(type=Check))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "initial",
        "started",
        "moving_to_reference",
        # NOTE: Pending is notified twice: once after moving to reference, once after adjusting position
        "pending",
        "pending",
        "done",
    ]

    for check in notified:
        generated_output.save_numbered(check.state, check)
