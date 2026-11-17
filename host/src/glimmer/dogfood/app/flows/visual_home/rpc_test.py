# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import measurement
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc
from glimmer.vision.image import VisionImage

from .machine import IMachine, create_machine_stub
from .rpc import Controller, Flow
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def set_nominal_homing_fiducial_position(settings_service: settingspkg.Service):
    def setter(value: Vec2Like):
        settings = settings_service.simplified()
        settings.nominal_homing_fiducial_position = Vec2(value)
        settings.homing_fiducial_hunt_position = Vec2(value)
        settings_service.save_and_apply(settings)

    return setter


@pytest.fixture
def service(
    machine: IMachine,
    settings_service: settingspkg.Service,
    image_saver: managed_images.WriterStub,
    set_nominal_homing_fiducial_position,
) -> Service:
    set_nominal_homing_fiducial_position((12, 13))

    return Service(
        machine=machine,
        settings=settings_service,
        images=image_saver,
    )


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    rpc_service = rpc.ServiceStub()

    rpc_service.register(
        Controller(
            rpcsvc=rpc_service,
            svc=service,
        )
    )

    async with rpc.create_test_client(rpc_service) as client:
        service.reset()
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    flow = await client.call("flows.visual_home.get", result_type=Flow)
    assert flow.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
    settings_service: settingspkg.Service,
):
    # Runs through the typical workflow where visual home is required and just requires a single, successful measurement
    # to finish
    flow = await client.call("flows.visual_home.start", result_type=Flow)

    assert flow.state == "started"
    assert flow.is_optional is False, "should be required"

    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(42, 24),
            image=VisionImage.create_empty(),
        )
    )

    flow = await client.call("flows.visual_home.measure", result_type=Flow)

    assert flow.state == "measured", "should have successfully measured"
    assert flow.position == (42, 24), "should have the measured position"
    assert flow.initial_position == (12, 13), "initial position should match settings"
    assert is_ok(flow.result), "should have a successful result"
    assert flow.result.value.image_url is not None, "should have a URL, since there is a result image"

    flow = await client.call("flows.visual_home.confirm_measured", result_type=Flow)

    assert flow.state == "done", "should be done after confirming measured"
    assert flow.was_manual is False
    assert flow.outcome == "completed"

    # Check saved settings
    settings = settings_service.simplified()
    assert settings.homing_fiducial_hunt_position == (42, 24), "should have saved the measured position"
    assert settings.homing_fiducial_light_sensitivity == flow.options.light_sensitivity
    assert settings.homing_fiducial_diameter == flow.options.diameter
    assert settings.homing_fiducial_margin == flow.options.margin

    # Check notifications
    notified = list(unique_justseen(client.notifications.of_type(type=Flow), key=lambda c: c.state))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "initial",
        "started",
        "moving_to_initial",
        "moved_to_initial",
        "measuring",
        "measured",
        "done",
    ], "should have received notifications for each state change"

    for flow in notified:
        generated_output.save_numbered(flow.state, flow)


@pytest.fixture
def homed_machine(machine: IMachine) -> IMachine:
    pstub.method(machine.is_visually_homed).return_value = True
    return machine


@pytest.mark.asyncio
async def test_optional_skip_flow(
    client: rpc.TestClient,
    homed_machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Tests the flow where the machine has already been visually homed before, so the check is optional and can be skipped
    flow = await client.call("flows.visual_home.start")

    assert flow.state == "started"
    assert flow.is_optional is True, "should be optional"
    generated_output.save("optional", flow)

    flow = await client.call("flows.visual_home.skip")

    assert flow.state == "done"
    assert flow.outcome == "skipped"
    generated_output.save("skipped", flow)


@pytest.mark.asyncio
async def test_optional_recheck_flow(
    client: rpc.TestClient,
    homed_machine: IMachine,
):
    # Tests the flow where the machine has already been visually homed before, but the user wants to re-check it
    await client.call("flows.visual_home.start")

    flow = await client.call("flows.visual_home.get", result_type=Flow)
    assert flow.state == "started"
    assert flow.is_optional is True, "should be optional"

    pstub.method(homed_machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(100, 200),
        )
    )

    await client.call("flows.visual_home.measure")

    flow = await client.call("flows.visual_home.get", result_type=Flow)
    assert flow.state == "measured"
    assert flow.position == (100, 200), "should have the new measured position"
    assert is_ok(flow.result), "should have a successful result"

    await client.call("flows.visual_home.confirm_measured")

    flow = await client.call("flows.visual_home.get", result_type=Flow)
    assert flow.state == "done"
    assert flow.was_manual is False
    assert flow.outcome == "completed"


@pytest.mark.asyncio
async def test_measure_fail_and_retry_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Tests the flow where the measurement fails the first time, but succeeds on a retry
    flow = await client.call("flows.visual_home.start", result_type=Flow)

    assert flow.state == "started"

    pstub.method(machine.measure_visual_home_position).return_value = Err(
        measurement.Error(
            "failed",
        )
    )

    flow = await client.call("flows.visual_home.measure", result_type=Flow)

    assert flow.state == "failed", "should be in failed state after failed measurement"
    assert is_err(flow.result), "should have an error result"
    generated_output.save("failed", flow)

    # Retry with a successful measurement
    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(55, 66),
        )
    )

    flow = await client.call("flows.visual_home.measure", result_type=Flow)

    assert flow.state == "measured", "should be in measured state after successful retry"
    assert flow.position == (55, 66), "should have the new measured position"
    assert is_ok(flow.result), "should have a successful result"

    flow = await client.call("flows.visual_home.confirm_measured")

    assert flow.state == "done"
    assert flow.outcome == "completed"

    # Check notifications
    notified_states = list(unique_justseen(c.state for c in client.notifications.of_type(type=Flow)))

    assert notified_states == [
        "initial",
        "started",
        "moving_to_initial",
        "moved_to_initial",
        "measuring",
        "failed",
        "measuring",
        "measured",
        "done",
    ], "should have received notifications for each state change"


@pytest.mark.asyncio
async def test_measure_and_fail_manual_flow(
    client: rpc.TestClient,
    machine: IMachine,
    set_nominal_homing_fiducial_position,
    settings_service: settingspkg.Service,
):
    # Tests the flow where the measurement fails, and the operator manually confirms the position
    set_nominal_homing_fiducial_position((42, 24))

    flow = await client.call("flows.visual_home.start", result_type=Flow)
    assert flow.state == "started"

    pstub.method(machine.measure_visual_home_position).return_value = Err(
        measurement.Error(
            "failed",
        )
    )

    flow = await client.call("flows.visual_home.measure", result_type=Flow)

    assert flow.state == "failed"
    assert is_err(flow.result)

    flow = await client.call("flows.visual_home.adjust_position", dict(position=Vec2(50, 50)), result_type=Flow)
    flow = await client.call("flows.visual_home.confirm_manual", result_type=Flow)

    assert flow.position == (50, 50), "should have the manually adjusted position"

    assert flow.state == "done"
    assert flow.outcome == "completed"
    assert flow.was_manual is True

    # Check the saved settings, it should have updated the hunt position but not the nominal one.
    settings = settings_service.simplified()
    assert settings.homing_fiducial_hunt_position == (50, 50), (
        "hunt position should be updated to the manually confirmed position"
    )
    assert settings.nominal_homing_fiducial_position == (42, 24), "nominal position should remain unchanged"


@pytest.mark.asyncio
async def test_adjust_position_behavior(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
    set_nominal_homing_fiducial_position,
):
    # Explicit tests for how adjust_position and measure interact, ensuring that the position is restored when a
    # measurement fails and is saved when it succeeds.
    set_nominal_homing_fiducial_position((42, 24))

    await client.call("flows.visual_home.start")

    pstub.method(machine.measure_visual_home_position).return_value = Err(measurement.Error(message="oh no"))

    flow = await client.call("flows.visual_home.measure")

    assert flow.state == "failed"
    assert flow.initial_position == (42, 24), "should be set from the machine"
    assert flow.position == flow.initial_position, "position should be restored after failed measurement"

    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(42, 24)), (
        "the last move should have been to return to the initial position"
    )

    flow = await client.call(
        "flows.visual_home.adjust_position",
        dict(position=Vec2(50, 50)),
        result_type=Flow,
    )

    assert flow.state == "modified", "should be in modified state after adjustment"
    assert flow.position == (50, 50), "should move to the adjusted position"
    generated_output.save("adjusted", flow)

    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(50, 50)), (
        "the last move should have been to the adjusted position"
    )

    flow = await client.call("flows.visual_home.measure", result_type=Flow)

    assert flow.state == "failed", "should still be failed since the measurement failed again"
    assert flow.position == (50, 50), "position should be restored to the adjusted position after failed measurement"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(50, 50)), (
        "the last move should have been to return to the adjusted position"
    )

    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(75, 75),
        )
    )

    flow = await client.call("flows.visual_home.measure", result_type=Flow)

    assert flow.state == "measured", "should be measured after successful measurement"
    assert flow.position == (75, 75), "position should be updated to the successfully measured position"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(75, 75)), (
        "the last move should have been to the successfully measured position"
    )
