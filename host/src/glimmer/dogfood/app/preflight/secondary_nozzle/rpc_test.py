# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.datastore import create_datastore_stub
from glimmer.dogfood.common.store.singleton import MemoryStore
from glimmer.vision.image import VisionImage

from . import model as m
from .machine import IMachine, create_machine_stub
from .rpc import Check, Controller
from .service import IDatastore, Service

REFERENCE_POSITION = Vec3(10, 20, 5)
INITIAL_OFFSET = Vec3(1, -1, 0)
INITIAL_POSITION = REFERENCE_POSITION - INITIAL_OFFSET
MEASURED_POSITION = (REFERENCE_POSITION - INITIAL_OFFSET).xy


@pytest.fixture
def machine() -> IMachine:
    machine = create_machine_stub()
    pstub.method(machine.measure_secondary_nozzle_position).return_value = Ok(
        measurement.XYMeasurement(
            MEASURED_POSITION,
            image=VisionImage.create_empty(),
        )
    )
    return machine


@pytest.fixture
def datastore(image_saver: managed_images.WriterStub) -> IDatastore:
    return create_datastore_stub(
        IDatastore,
        check=MemoryStore(m.Check()),
        calibration=MemoryStore(
            calpkg.Calibration(
                bottom_camera_position=REFERENCE_POSITION,
                secondary_nozzle_offset=INITIAL_OFFSET,
            )
        ),
        images=image_saver,
    )


@pytest.fixture
def service(
    machine: IMachine,
    datastore: IDatastore,
) -> Service:
    return Service(
        machine=machine,
        datastore=datastore,
        on_changed=Emitter(),
        on_done=Emitter(),
    )


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    controller = Controller(service=service)
    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("preflight.secondary_nozzle.get")
    assert isinstance(check, Check)
    assert check.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    datastore: IDatastore,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Runs through the typical workflow where secondary nozzle adjustment is required and just requires a single,
    # successful measurement to finish
    check = await client.call("preflight.secondary_nozzle.get", result_type=Check)
    assert check.state == "initial"

    check = await client.call("preflight.secondary_nozzle.start", result_type=Check)
    assert check.state == "started"
    assert check.offset == INITIAL_OFFSET
    assert check.reference_position == REFERENCE_POSITION

    check = await client.call("preflight.secondary_nozzle.move_to_reference", result_type=Check)

    assert pstub.method(machine.move_secondary_nozzle_uncalibrated).last_call == pstub.call(INITIAL_POSITION)

    check = await client.call("preflight.secondary_nozzle.measure", result_type=Check)

    assert check.state == "measured", "should be measured after successful measurement"
    assert is_ok(check.result), "result should be Ok"
    assert check.position.xy == MEASURED_POSITION, "position should be updated to the measured position"
    assert check.offset == INITIAL_OFFSET, "offset should remain the same since the initial offset is correct"
    assert check.result.value.image_url is not None, "should have published the measurement's image"

    check = await client.call("preflight.secondary_nozzle.confirm_measured", result_type=Check)

    assert check.state == "done", "should be done after confirming measurement"
    assert check.outcome == "completed", "outcome should be completed"
    assert check.was_manual is False, "should not be marked as manual"

    assert pstub.method(machine.confirm_secondary_nozzle_offset).last_call == pstub.call(INITIAL_OFFSET), (
        "should've saved the nozzle offset"
    )

    # Check saved calibration
    with datastore.ro() as ds:
        cal = ds.calibration.get()
        assert cal is not None
        assert cal.secondary_nozzle_offset == INITIAL_OFFSET, "should've saved the nozzle offset to calibration"

    # Check notifications
    notified = list(unique_justseen(client.notifications.of_type(type=Check), key=lambda c: c.state))
    notified_states = [c.state for c in notified]
    assert notified_states == [
        "initial",
        "started",
        "moving_to_reference",
        "moved_to_reference",
        "measuring",
        "measured",
        "done",
    ], "should have notified all state changes in order"

    for check in notified:
        generated_output.save_numbered(check.state, check)


@pytest.mark.asyncio
async def test_measure_fail_and_manual_flow(
    datastore: IDatastore,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Runs through a workflow where the measurement fails and the operator has to confirm manually
    check = await client.call("preflight.secondary_nozzle.start", result_type=Check)
    check = await client.call("preflight.secondary_nozzle.move_to_reference", result_type=Check)

    pstub.method(machine.measure_secondary_nozzle_position).return_value = Err(
        measurement.Error(
            "measurement failed",
        )
    )

    check = await client.call("preflight.secondary_nozzle.measure", result_type=Check)

    assert check.state == "failed", "should be in failed state after measurement failure"
    assert is_err(check.result), "result should be Err"
    generated_output.save("failed", check)

    check = await client.call(
        "preflight.secondary_nozzle.adjust_position",
        dict(position=(10, 20)),
        result_type=Check,
    )
    assert check.state == "modified", "should be in modified state after adjusting position"
    generated_output.save("modified", check)

    check = await client.call("preflight.secondary_nozzle.confirm_manual", result_type=Check)

    assert check.position == Vec3(10, 20, INITIAL_POSITION.z), "position should be updated to the adjusted position"
    assert check.offset == (0, 0, 0), "offset should be updated based on the adjusted position"
    assert check.state == "done", "should be done after confirming manual"
    assert check.outcome == "completed", "outcome should be completed"
    assert check.was_manual is True, "should be marked as manual"

    # Check saved calibration
    assert pstub.method(machine.confirm_secondary_nozzle_offset).last_call == pstub.call(check.offset), (
        "should've confirmed the manually confirmed nozzle offset"
    )

    with datastore.ro() as ds:
        cal = ds.calibration.get()
        assert cal is not None
        assert cal.secondary_nozzle_offset == check.offset, "should've saved the nozzle offset to calibration"
