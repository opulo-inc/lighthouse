# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.result import Err, Ok
from glimmer.dogfood2.app.conftest import GeneratedOutputFixture
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub
from glimmer.dogfood2.common import rpc

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, setup
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def check() -> CheckRepositoryStub:
    return CheckRepositoryStub(value=model.Check())


@pytest.fixture
def create_service(machine: IMachine, check: CheckRepositoryStub) -> Callable[[], Service]:
    def factory():
        return Service(machine=machine, check=check)

    return factory


@pytest.fixture
def client(check, create_service) -> rpc.TestClient:
    rpc_service = rpc.TestService()
    setup(
        rpc=rpc_service,
        repository=check,
        create_service=create_service,
    )
    return rpc.TestClient(rpc_service)


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    response = await client.call("preflight.mechanical_home.get", result_type=Check)
    assert isinstance(response, Check)
    assert response.state == "initial"


@pytest.mark.asyncio
async def test_not_homed_flow(
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    # Tests the flow where the machine hasn't been homed before.
    check = await client.call("preflight.mechanical_home.get", result_type=Check)
    assert check.state == "initial", "should be at the initial state, since it hasn't been started"

    check = await client.call("preflight.mechanical_home.start", result_type=Check)

    assert check.state == "prepared", "should have proceeded to prepared since homing is required"
    assert check.is_optional is False, "should not be optional"

    check = await client.call("preflight.mechanical_home.home", result_type=Check)

    assert check.state == "homed"
    assert isinstance(check.result, Ok)

    check = await client.call("preflight.mechanical_home.confirm", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed"

    # Check notifications
    notified = client.notifications.pluck("mechanical_home", type=Check)
    notified_states = [c.state for c in notified]

    assert notified_states == [
        # NOTE: Preparing is notified twice due to `start()` calling `prepare()` and both triggering notifications.
        "preparing",
        "preparing",
        "prepared",
        "homing",
        "homed",
        "done",
    ], "should have notified all state transitions"

    for check in notified[1:]:
        generated_output.save(check.state, check, numbered=True)


@pytest.mark.asyncio
async def test_already_homed_skip_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    pstub.method(machine.is_mechanically_homed).return_value = True

    check = await client.call("preflight.mechanical_home.start", result_type=Check)

    assert check.state == "homed", "should be set to homed since it is already homed"
    assert check.is_optional is True, "should be optional since it was already homed"
    generated_output.save("optional", check)

    check = await client.call("preflight.mechanical_home.skip", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "skipped"
    generated_output.save("skipped", check)


@pytest.mark.asyncio
async def test_already_homed_recheck_flow(client: rpc.TestClient, machine: IMachine):
    pstub.method(machine.is_mechanically_homed).return_value = True

    check = await client.call("preflight.mechanical_home.start", result_type=Check)

    assert check.state == "homed"
    assert check.is_optional is True

    check = await client.call("preflight.mechanical_home.prepare", result_type=Check)

    assert check.is_optional is False, "should not be optional after prepare, since it disables steppers"

    await client.call("preflight.mechanical_home.home", result_type=Check)

    check = await client.call("preflight.mechanical_home.confirm", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed"


@pytest.mark.asyncio
async def test_home_error_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    pstub.method(machine.mechanical_home).return_value = Err(RuntimeError("homing failed"))

    await client.call("preflight.mechanical_home.start", result_type=Check)
    check = await client.call("preflight.mechanical_home.home", result_type=Check)

    assert check.state == "failed"
    assert isinstance(check.result, Err)
    assert check.result.error.string == "homing failed"
    generated_output.save("failed", check)

    # retry
    pstub.method(machine.mechanical_home).return_value = Ok(None)

    check = await client.call("preflight.mechanical_home.home", result_type=Check)

    assert check.state == "homed"
    assert isinstance(check.result, Ok)

    check = await client.call("preflight.mechanical_home.confirm", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed"
