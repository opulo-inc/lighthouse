# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator, Callable

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app.calibration.model import Calibration
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.managed_images.store import SupportsSaveImageStub
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.common import datastore, rpc
from glimmer.vision.image import VisionImage

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, Controller
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def store() -> datastore.Memory:
    store = datastore.Memory()
    with store.writer(silent=True) as s:
        s.save(model.Check())
        s.save(
            Calibration(
                visual_home_position=Vec2(),
                bottom_camera_position=Vec3(),
                bottom_camera_pixels_per_mm=1,
                primary_nozzle_offset=Vec3(),
                secondary_nozzle_offset=Vec3(),
                workplane_z=0,
            )
        )
    return store


@pytest.fixture
def image_saver() -> SupportsSaveImageStub:
    return SupportsSaveImageStub()


@pytest.fixture
def create_service(
    machine: IMachine,
    store: datastore.Memory,
    image_saver: SupportsSaveImageStub,
) -> Callable[[], Service]:
    def factory():
        return Service(
            machine=machine,
            store=store,
            images=image_saver,
        )

    return factory


@pytest_asyncio.fixture
async def client(create_service: Callable[[], Service]) -> AsyncGenerator[rpc.TestClient]:
    controller = Controller(create_service=create_service)
    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("preflight.visual_home.get", result_type=Check)
    assert check.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    store: datastore.Memory,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Runs through the typical workflow where visual home is required and just requires a single, successful measurement
    # to finish
    check = await client.call("preflight.visual_home.start", result_type=Check)

    assert check.state == "started"
    assert check.is_optional is False, "should be required"

    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(42, 24),
            image=VisionImage.create_empty(),
        )
    )

    check = await client.call("preflight.visual_home.measure", result_type=Check)

    assert check.state == "measured", "should have successfully measured"
    assert check.position == (42, 24), "should have the measured position"
    assert check.initial_position == (0, 0)
    assert is_ok(check.result), "should have a successful result"
    assert check.result.value.image_url is not None, "should have a URL, since there is a result image"

    check = await client.call("preflight.visual_home.confirm_measured", result_type=Check)

    assert check.state == "done", "should be done after confirming measured"
    assert check.was_manual is False
    assert check.is_done is True
    assert check.outcome == "completed"

    # Check calibration
    assert store.get(Calibration).visual_home_position == Vec2(42, 24), (
        "should have updated the visual home position in the calibration"
    )
    assert store.singleton_save_counts[Calibration] == 1, "should have saved the calibration once"

    # Check notifications
    notified = list(unique_justseen(client.notifications.of_type(type=Check), key=lambda c: c.state))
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

    for check in notified:
        generated_output.save_numbered(check.state, check)


@pytest.fixture
def homed_machine(machine: IMachine) -> IMachine:
    pstub.method(machine.is_visually_homed).return_value = True
    return machine


@pytest.mark.asyncio
async def test_optional_skip_flow(
    store: datastore.Memory,
    client: rpc.TestClient,
    homed_machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Tests the flow where the machine has already been visually homed before, so the check is optional and can be skipped
    check = await client.call("preflight.visual_home.start")

    assert check.state == "started"
    assert check.is_optional is True, "should be optional"
    generated_output.save("optional", check)

    check = await client.call("preflight.visual_home.skip")

    assert check.state == "done"
    assert check.outcome == "skipped"
    generated_output.save("skipped", check)

    assert store.singleton_save_counts[Calibration] == 0, "should not have modified calibration"


@pytest.mark.asyncio
async def test_optional_recheck_flow(
    store: datastore.Memory,
    client: rpc.TestClient,
    homed_machine: IMachine,
):
    # Tests the flow where the machine has already been visually homed before, but the user wants to re-check it
    await client.call("preflight.visual_home.start")

    check = await client.call("preflight.visual_home.get", result_type=Check)
    assert check.state == "started"
    assert check.is_optional is True, "should be optional"

    pstub.method(homed_machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(100, 200),
        )
    )

    await client.call("preflight.visual_home.measure")

    check = await client.call("preflight.visual_home.get", result_type=Check)
    assert check.state == "measured"
    assert check.position == (100, 200), "should have the new measured position"
    assert is_ok(check.result), "should have a successful result"

    await client.call("preflight.visual_home.confirm_measured")

    check = await client.call("preflight.visual_home.get", result_type=Check)
    assert check.state == "done"
    assert check.was_manual is False
    assert check.is_done is True
    assert check.outcome == "completed"

    assert store.get(Calibration).visual_home_position == Vec2(100, 200), (
        "should have updated the visual home position in the calibration to the new measurement"
    )
    assert store.singleton_save_counts[Calibration] == 1, "should have saved the calibration once"


@pytest.mark.asyncio
async def test_measure_fail_and_retry_flow(
    store: datastore.Memory,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Tests the flow where the measurement fails the first time, but succeeds on a retry
    check = await client.call("preflight.visual_home.start", result_type=Check)

    assert check.state == "started"

    pstub.method(machine.measure_visual_home_position).return_value = Err(
        measurement.Error(
            "failed",
        )
    )

    check = await client.call("preflight.visual_home.measure", result_type=Check)

    assert check.state == "failed", "should be in failed state after failed measurement"
    assert is_err(check.result), "should have an error result"
    generated_output.save("failed", check)

    # Retry with a successful measurement
    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(55, 66),
        )
    )

    check = await client.call("preflight.visual_home.measure", result_type=Check)

    assert check.state == "measured", "should be in measured state after successful retry"
    assert check.position == (55, 66), "should have the new measured position"
    assert is_ok(check.result), "should have a successful result"

    check = await client.call("preflight.visual_home.confirm_measured")

    assert check.state == "done"
    assert check.outcome == "completed"

    # Check calibration
    assert store.get(Calibration).visual_home_position == Vec2(55, 66), (
        "should have updated the visual home position in the calibration to the new measurement after retry"
    )
    assert store.singleton_save_counts[Calibration] == 1, "should have saved the calibration once"

    # Check notifications
    notified_states = list(unique_justseen(c.state for c in client.notifications.of_type(type=Check)))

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
    store: datastore.Memory,
    client: rpc.TestClient,
    machine: IMachine,
):
    # Tests the flow where the measurement fails, and the operator manually confirms the position
    store.get(Calibration).visual_home_position = Vec2(42, 24)

    check = await client.call("preflight.visual_home.start", result_type=Check)
    assert check.state == "started"

    pstub.method(machine.measure_visual_home_position).return_value = Err(
        measurement.Error(
            "failed",
        )
    )

    check = await client.call("preflight.visual_home.measure", result_type=Check)

    assert check.state == "failed"
    assert is_err(check.result)

    check = await client.call("preflight.visual_home.confirm_manual", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed"
    assert check.was_manual is True

    # Check the calibration, it should have been updated to the manually confirmed position, which is the same
    # as the start position
    assert store.get(Calibration).visual_home_position == Vec2(42, 24), (
        "should have updated the visual home position in the calibration to the manually confirmed position"
    )
    assert store.singleton_save_counts[Calibration] == 1, "should have saved the calibration once"


@pytest.mark.asyncio
async def test_adjust_position_behavior(
    store: datastore.Memory,
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Explicit tests for how adjust_position and measure interact, ensuring that the position is restored when a
    # measurement fails and is saved when it succeeds.
    store.get(Calibration).visual_home_position = Vec2(42, 24)

    await client.call("preflight.visual_home.start")

    pstub.method(machine.measure_visual_home_position).return_value = Err(measurement.Error(message="oh no"))

    check = await client.call("preflight.visual_home.measure")

    assert check.state == "failed"
    assert check.initial_position == (42, 24), "should be set from the machine"
    assert check.position == check.initial_position, "position should be restored after failed measurement"

    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(42, 24)), (
        "the last move should have been to return to the initial position"
    )

    check = await client.call(
        "preflight.visual_home.adjust_position",
        dict(position=Vec2(50, 50)),
        result_type=Check,
    )

    assert check.state == "modified", "should be in modified state after adjustment"
    assert check.position == (50, 50), "should move to the adjusted position"
    generated_output.save("adjusted", check)

    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(50, 50)), (
        "the last move should have been to the adjusted position"
    )

    check = await client.call("preflight.visual_home.measure", result_type=Check)

    assert check.state == "failed", "should still be failed since the measurement failed again"
    assert check.position == (50, 50), "position should be restored to the adjusted position after failed measurement"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(50, 50)), (
        "the last move should have been to return to the adjusted position"
    )

    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(75, 75),
        )
    )

    check = await client.call("preflight.visual_home.measure", result_type=Check)

    assert check.state == "measured", "should be measured after successful measurement"
    assert check.position == (75, 75), "position should be updated to the successfully measured position"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(75, 75)), (
        "the last move should have been to the successfully measured position"
    )
