# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app import managed_images, settings
from glimmer.dogfood.app.checks import measurement
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc
from glimmer.vision.image import VisionImage

from .machine import IMachine, create_machine_stub
from .rpc import Controller, Flow
from .service import Service

INITIAL_POSITION = Vec3(10, 20, 5)
INITIAL_PIXELS_PER_MM = 42


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture(autouse=True)
def apply_settings(settings_service: settings.Service):
    settings = settings_service.simplified()
    settings.bottom_camera_position = INITIAL_POSITION.xy
    settings.bottom_camera_focal_z = INITIAL_POSITION.z
    settings.bottom_camera_pixels_per_mm = INITIAL_PIXELS_PER_MM
    settings_service.save_and_apply(settings)


@pytest_asyncio.fixture
async def client(
    machine: IMachine,
    settings_service: settings.Service,
    image_saver: managed_images.WriterStub,
) -> AsyncGenerator[rpc.TestClient]:
    service = Service(
        machine=machine,
        settings=settings_service,
        images=image_saver,
    )

    rpcsvc = rpc.ServiceStub()
    rpcsvc.register(Controller(rpcsvc=rpcsvc, svc=service))

    async with rpc.create_test_client(rpcsvc) as client:
        service.reset()
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    response = await client.call("flows.bottom_camera.get", result_type=Flow)
    assert isinstance(response, Flow)
    assert response.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    settings_service: settings.Service,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    flow = await client.call("flows.bottom_camera.get", result_type=Flow)
    assert flow.state == "initial"

    flow = await client.call("flows.bottom_camera.start", result_type=Flow)

    assert flow.state == "started"

    flow = await client.call("flows.bottom_camera.move_to_initial", result_type=Flow)

    assert flow.state == "moved_to_initial"
    assert flow.position == INITIAL_POSITION
    assert flow.pixels_per_mm == INITIAL_PIXELS_PER_MM
    assert pstub.method(machine.move_bottom_camera_nozzle).last_call == pstub.call(INITIAL_POSITION), (
        "the last move should have been to the initial position"
    )

    expected_position = Vec3(11, 19, INITIAL_POSITION.z)
    pstub.method(machine.measure_bottom_camera_position).return_value = Ok(
        measurement.XYMeasurement(
            expected_position.xy,
            image=VisionImage.create_empty(),
        )
    )

    flow = await client.call("flows.bottom_camera.measure_position", result_type=Flow)

    assert flow.state == "position_measured"
    assert flow.position == expected_position, "position should be updated to the measured position"
    assert is_ok(flow.position_result), "should have a successful position result"
    assert flow.position_result.value.image_url is not None, "should have published the measurement's image"

    assert pstub.method(machine.move_bottom_camera_nozzle).last_call == pstub.call(expected_position), (
        "the last move should have been to the measured position"
    )

    flow = await client.call("flows.bottom_camera.confirm_measured_position", result_type=Flow)

    assert flow.state == "position_confirmed"

    assert pstub.method(machine.confirm_bottom_camera_position).last_call == pstub.call(expected_position), (
        "should have confirmed the measured position on the machine"
    )

    expected_pixels_per_mm = 41
    pstub.method(machine.measure_bottom_camera_pixels_per_mm).return_value = Ok(
        measurement.ScalarMeasurement(
            expected_pixels_per_mm,
            image=VisionImage.create_empty(),
        )
    )

    flow = await client.call("flows.bottom_camera.measure_pixels_per_mm", result_type=Flow)

    assert flow.state == "pixels_per_mm_measured"
    assert flow.pixels_per_mm == expected_pixels_per_mm, "pixels_per_mm should be updated to the measured value"
    assert is_ok(flow.pixels_per_mm_result), "should have a successful pixels_per_mm result"
    assert flow.pixels_per_mm_result.value.image_url is not None, "should have published the measurement's image"

    flow = await client.call("flows.bottom_camera.confirm_measured_pixels_per_mm", result_type=Flow)

    assert flow.state == "done"
    assert flow.outcome == "completed"

    assert pstub.method(machine.confirm_bottom_camera_pixels_per_mm).last_call == pstub.call(expected_pixels_per_mm), (
        "should have set the measured pixels_per_mm on the machine"
    )

    # Check saved calibration
    settings = settings_service.simplified()

    assert settings.bottom_camera_position == expected_position.xy, "calibration should have the measured position"
    assert settings.bottom_camera_focal_z == expected_position.z, "calibration should have the measured focal z"
    assert settings.bottom_camera_pixels_per_mm == expected_pixels_per_mm, (
        "calibration should have the measured pixels_per_mm"
    )

    # Check notifications
    notified = list(unique_justseen(client.notifications.of_type(type=Flow), key=lambda c: c.state))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "initial",
        "started",
        "moving_to_initial",
        "moved_to_initial",
        "measuring_position",
        "position_measured",
        "position_confirmed",
        "measuring_pixels_per_mm",
        "pixels_per_mm_measured",
        "done",
    ], "should have received notifications for each state change"

    for flow in notified:
        generated_output.save_numbered(flow.state, flow)


@pytest.mark.asyncio
async def test_manual_flow(
    settings_service: settings.Service,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    await client.call("flows.bottom_camera.start", result_type=Flow)
    await client.call("flows.bottom_camera.move_to_initial", result_type=Flow)

    pstub.method(machine.measure_bottom_camera_position).return_value = Err(
        measurement.Error("measurement failed"),
    )
    pstub.method(machine.measure_bottom_camera_pixels_per_mm).return_value = Err(
        measurement.Error("measurement failed"),
    )

    flow = await client.call("flows.bottom_camera.measure_position", result_type=Flow)

    assert flow.state == "position_failed"
    assert is_err(flow.position_result)
    assert flow.position == INITIAL_POSITION, "position should remain at the initial position after failed measurement"
    generated_output.save(flow.state, flow)

    manual_position = Vec3(15, 25, 3)

    flow = await client.call(
        "flows.bottom_camera.adjust_position",
        dict(position=manual_position),
        result_type=Flow,
    )

    assert flow.state == "position_modified"
    assert flow.position == manual_position, "position should be updated to the manually adjusted position"
    generated_output.save(flow.state, flow)

    await client.call("flows.bottom_camera.confirm_manual_position", result_type=Flow)

    assert pstub.method(machine.confirm_bottom_camera_position).last_call == pstub.call(manual_position), (
        "should have confirmed the manually adjusted position on the machine"
    )

    flow = await client.call("flows.bottom_camera.measure_pixels_per_mm", result_type=Flow)

    assert flow.state == "pixels_per_mm_failed"
    assert is_err(flow.pixels_per_mm_result)
    assert flow.pixels_per_mm == INITIAL_PIXELS_PER_MM, (
        "pixels_per_mm should remain at the initial value after failed measurement"
    )
    generated_output.save(flow.state, flow)

    flow = await client.call("flows.bottom_camera.confirm_manual_pixels_per_mm", result_type=Flow)

    assert pstub.method(machine.confirm_bottom_camera_pixels_per_mm).last_call == pstub.call(INITIAL_PIXELS_PER_MM)

    assert flow.state == "done"
    assert flow.outcome == "completed"

    # Check saved calibration
    settings = settings_service.simplified()

    assert settings.bottom_camera_position == manual_position.xy, "calibration should have the manual position"
    assert settings.bottom_camera_focal_z == manual_position.z, "calibration should have the manual focal z"
    assert settings.bottom_camera_pixels_per_mm == INITIAL_PIXELS_PER_MM, (
        "calibration should have the initial pixels_per_mm since we confirmed the initial value after failed measurement"
    )
