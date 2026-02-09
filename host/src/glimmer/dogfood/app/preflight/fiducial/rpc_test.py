# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app import job
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import measurement
from glimmer.dogfood.app.preflight.check import CheckSavedEvent, StoreStub
from glimmer.dogfood.common import rpc
from glimmer.vision.image import VisionImage

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, Controller
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def fiducial(example_job: job.Job) -> job.Fiducial:
    board = example_job.boards["ring-light"]
    fiducial = board.fiducials["FID1"]
    return fiducial


@pytest.fixture
def store(fiducial: job.Fiducial) -> StoreStub[model.Check]:
    return StoreStub(
        check_=model.Check(
            fiducial=fiducial,
        )
    )


@pytest.fixture
def create_service(
    machine: IMachine,
    store: StoreStub[model.Check],
    image_saver: ImageSaver,
) -> Callable[[], Service]:
    def factory():
        return Service(
            machine=machine,
            store=store,
            image_saver=image_saver,
        )

    return factory


@pytest.fixture
def client(store: StoreStub[model.Check], create_service) -> rpc.TestClient:
    rpc_service = rpc.TestService()

    rpc_service.register(Controller(create_service=create_service))

    def handle_saved(event: CheckSavedEvent):
        assert isinstance(event.check, model.Check)
        rpc_service.notify(
            "preflight.fiducial",
            [Check.from_model(event.check)],
        )

    store.on_saved.add_listener(handle_saved)

    return rpc.TestClient(rpc_service)


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    response = await client.call("preflight.fiducial.get", result_type=Check)
    assert isinstance(response, Check)
    assert response.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Runs through the typical workflow where the fiducial just needs requires a single, successful measurement to finish
    check = await client.call("preflight.fiducial.get", result_type=Check)
    assert check.state == "initial"

    await client.call("preflight.fiducial.start", result_type=Check)
    check = await client.call("preflight.fiducial.move_to_initial", result_type=Check)

    assert check.state == "moved_to_initial"

    pstub.method(machine.measure_fiducial_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(42, 24),
            image=VisionImage.create_empty(),
        )
    )

    check = await client.call("preflight.fiducial.measure", result_type=Check)

    assert check.state == "measured"
    assert check.position == (42, 24), "should have the measured position"
    assert is_ok(check.result), "should have a successful result"
    assert check.result.value.image_url is not None, "should have published the measurement's image"

    await client.call("preflight.fiducial.confirm_measured")

    check = await client.call("preflight.fiducial.get", result_type=Check)
    assert check.state == "done", "should be done after confirming measured"
    assert check.was_manual is False
    assert check.is_done is True
    assert check.outcome == "completed"

    # Check notifications
    notified = list(unique_justseen(client.notifications.pluck(type=Check), key=lambda c: c.state))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "started",
        "moving_to_initial",
        "moved_to_initial",
        "measuring",
        "measured",
        "done",
    ], "should have received notifications for each state change"

    for check in notified:
        generated_output.save(check.state, check, numbered=True)


@pytest.mark.asyncio
async def test_measure_fail_and_retry_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Runs through a workflow where the initial measurement fails, then is retried successfully
    await client.call("preflight.fiducial.start", result_type=Check)
    await client.call("preflight.fiducial.move_to_initial", result_type=Check)

    pstub.method(machine.measure_fiducial_position).return_value = Err(
        measurement.Error(
            "measurement failed",
            image=VisionImage.create_empty(),
        )
    )

    check = await client.call("preflight.fiducial.measure", result_type=Check)

    assert check.state == "failed", "should in failed state after measurement failure"
    assert is_err(check.result), "should have an error result"
    generated_output.save("failed", check)

    # Retry measurement with success
    pstub.method(machine.measure_fiducial_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(55, 33),
            image=VisionImage.create_empty(),
        )
    )

    check = await client.call("preflight.fiducial.measure", result_type=Check)

    assert check.state == "measured"
    assert check.position == (55, 33), "should have the measured position"
    assert is_ok(check.result), "should have a successful result"

    await client.call("preflight.fiducial.confirm_measured")

    check = await client.call("preflight.fiducial.get", result_type=Check)
    assert check.state == "done"
    assert check.was_manual is False
    assert check.is_done is True
    assert check.outcome == "completed"


@pytest.mark.asyncio
async def test_measure_and_fail_manual_flow(client: rpc.TestClient, machine: IMachine):
    # Tests the flow where the measurement fails, and the operator manually confirms the position
    await client.call("preflight.fiducial.start", result_type=Check)
    await client.call("preflight.fiducial.move_to_initial", result_type=Check)

    pstub.method(machine.measure_fiducial_position).return_value = Err(
        measurement.Error(
            "failed",
        )
    )

    check = await client.call("preflight.fiducial.measure", result_type=Check)

    assert check.state == "failed"
    assert is_err(check.result), "should have an error result"

    check = await client.call("preflight.fiducial.confirm_manual")

    check = await client.call("preflight.fiducial.get", result_type=Check)
    assert check.state == "done"
    assert check.position == check.initial_position, (
        "should be the same as the initial position, since it wasn't adjusted"
    )
    assert check.was_manual is True
    assert check.is_done is True
    assert check.outcome == "completed"


@pytest.fixture
def confirmed_fiducial(store: StoreStub[model.Check]) -> None:
    check = store.check()
    fiducial = check.fiducial
    fiducial.confirmed_position = fiducial.position
    store.check_ = model.Check(
        fiducial=fiducial,
    )


@pytest.mark.asyncio
async def test_optional_skip_flow(
    confirmed_fiducial,
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    check = await client.call("preflight.fiducial.start", result_type=Check)

    assert check.state == "started"
    assert check.is_optional is True, "should be optional"
    generated_output.save("optional", check)

    check = await client.call("preflight.fiducial.skip", result_type=Check)
    assert check.state == "done", "should be done after skipping"
    assert check.outcome == "skipped"
