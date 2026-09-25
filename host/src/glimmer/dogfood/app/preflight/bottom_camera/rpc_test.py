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
from glimmer.dogfood.app import managed_images, service_context
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.singleton import MemoryStore
from glimmer.vision.image import VisionImage

from . import model as m
from .machine import IMachine, create_machine_stub
from .rpc import Check, Controller
from .service import Service

INITIAL_POSITION = Vec3(10, 20, 5)
INITIAL_PIXELS_PER_MM = 42


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture(autouse=True)
def apply_settings(settings_service: settingspkg.Service):
    settings = settings_service.get()
    settings.bottom_camera_position = INITIAL_POSITION.xy
    settings.bottom_camera_focal_z = INITIAL_POSITION.z
    settings.bottom_camera_pixels_per_mm = INITIAL_PIXELS_PER_MM
    settings_service.save_and_apply(settings)


@pytest_asyncio.fixture
async def client(
    machine: IMachine,
    settings_service: settingspkg.Service,
    image_saver: managed_images.WriterStub,
) -> AsyncGenerator[rpc.TestClient]:
    service = Service(
        machine=machine,
        store=MemoryStore(m.Check()),
        settings=settings_service,
        images=image_saver,
    )

    controller = Controller(
        ctx=service_context.create_passthrough(service),
        ro_ctx=service_context.create_passthrough(service),
    )

    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    response = await client.call("preflight.bottom_camera.get", result_type=Check)
    assert isinstance(response, Check)
    assert response.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    settings_service: settingspkg.Service,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    check = await client.call("preflight.bottom_camera.get", result_type=Check)
    assert check.state == "initial"

    check = await client.call("preflight.bottom_camera.start", result_type=Check)

    assert check.state == "started"

    check = await client.call("preflight.bottom_camera.move_to_initial", result_type=Check)

    assert check.state == "moved_to_initial"
    assert check.position == INITIAL_POSITION
    assert check.pixels_per_mm == INITIAL_PIXELS_PER_MM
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

    check = await client.call("preflight.bottom_camera.measure_position", result_type=Check)

    assert check.state == "position_measured"
    assert check.position == expected_position, "position should be updated to the measured position"
    assert is_ok(check.position_result), "should have a successful position result"
    assert check.position_result.value.image_url is not None, "should have published the measurement's image"

    assert pstub.method(machine.move_bottom_camera_nozzle).last_call == pstub.call(expected_position), (
        "the last move should have been to the measured position"
    )

    check = await client.call("preflight.bottom_camera.confirm_measured_position", result_type=Check)

    assert check.state == "position_confirmed"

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

    check = await client.call("preflight.bottom_camera.measure_pixels_per_mm", result_type=Check)

    assert check.state == "pixels_per_mm_measured"
    assert check.pixels_per_mm == expected_pixels_per_mm, "pixels_per_mm should be updated to the measured value"
    assert is_ok(check.pixels_per_mm_result), "should have a successful pixels_per_mm result"
    assert check.pixels_per_mm_result.value.image_url is not None, "should have published the measurement's image"

    check = await client.call("preflight.bottom_camera.confirm_measured_pixels_per_mm", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed"

    assert pstub.method(machine.confirm_bottom_camera_pixels_per_mm).last_call == pstub.call(expected_pixels_per_mm), (
        "should have set the measured pixels_per_mm on the machine"
    )

    # Check saved calibration
    settings = settings_service.get()

    assert settings is not None
    assert settings.bottom_camera_position == expected_position.xy, "calibration should have the measured position"
    assert settings.bottom_camera_focal_z == expected_position.z, "calibration should have the measured focal z"
    assert settings.bottom_camera_pixels_per_mm == expected_pixels_per_mm, (
        "calibration should have the measured pixels_per_mm"
    )

    # Check notifications
    notified = list(unique_justseen(client.notifications.of_type(type=Check), key=lambda c: c.state))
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

    for check in notified:
        generated_output.save_numbered(check.state, check)


@pytest.mark.asyncio
async def test_manual_flow(
    settings_service: settingspkg.Service,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    await client.call("preflight.bottom_camera.start", result_type=Check)
    await client.call("preflight.bottom_camera.move_to_initial", result_type=Check)

    pstub.method(machine.measure_bottom_camera_position).return_value = Err(
        measurement.Error("measurement failed"),
    )
    pstub.method(machine.measure_bottom_camera_pixels_per_mm).return_value = Err(
        measurement.Error("measurement failed"),
    )

    check = await client.call("preflight.bottom_camera.measure_position", result_type=Check)

    assert check.state == "position_failed"
    assert is_err(check.position_result)
    assert check.position == INITIAL_POSITION, "position should remain at the initial position after failed measurement"
    generated_output.save(check.state, check)

    manual_position = Vec3(15, 25, 3)

    check = await client.call(
        "preflight.bottom_camera.adjust_position",
        dict(position=manual_position),
        result_type=Check,
    )

    assert check.state == "position_modified"
    assert check.position == manual_position, "position should be updated to the manually adjusted position"
    generated_output.save(check.state, check)

    await client.call("preflight.bottom_camera.confirm_manual_position", result_type=Check)

    assert pstub.method(machine.confirm_bottom_camera_position).last_call == pstub.call(manual_position), (
        "should have confirmed the manually adjusted position on the machine"
    )

    check = await client.call("preflight.bottom_camera.measure_pixels_per_mm", result_type=Check)

    assert check.state == "pixels_per_mm_failed"
    assert is_err(check.pixels_per_mm_result)
    assert check.pixels_per_mm == INITIAL_PIXELS_PER_MM, (
        "pixels_per_mm should remain at the initial value after failed measurement"
    )
    generated_output.save(check.state, check)

    check = await client.call("preflight.bottom_camera.confirm_manual_pixels_per_mm", result_type=Check)

    assert pstub.method(machine.confirm_bottom_camera_pixels_per_mm).last_call == pstub.call(INITIAL_PIXELS_PER_MM)

    assert check.state == "done"
    assert check.outcome == "completed"

    # Check saved calibration
    settings = settings_service.get()

    assert settings.bottom_camera_position == manual_position.xy, "calibration should have the manual position"
    assert settings.bottom_camera_focal_z == manual_position.z, "calibration should have the manual focal z"
    assert settings.bottom_camera_pixels_per_mm == INITIAL_PIXELS_PER_MM, (
        "calibration should have the initial pixels_per_mm since we confirmed the initial value after failed measurement"
    )
