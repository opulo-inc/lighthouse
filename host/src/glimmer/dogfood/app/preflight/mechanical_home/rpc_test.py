# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.preflight.check import StoreStub
from glimmer.dogfood.common import rpc

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, setup
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def store() -> StoreStub[model.Check]:
    return StoreStub(check_=model.Check())


@pytest.fixture
def create_service(machine: IMachine, store: StoreStub[model.Check]) -> Callable[[], Service]:
    def factory():
        return Service(machine=machine, store=store)

    return factory


@pytest.fixture
def client(store: StoreStub[model.Check], create_service: Callable[[], Service]) -> rpc.TestClient:
    rpc_service = rpc.TestService()
    setup(
        rpc=rpc_service,
        create_service=create_service,
        on_check_saved=store.on_saved.add_listener,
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
    notified = list(unique_justseen(client.notifications.pluck(type=Check), key=lambda c: c.state))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "preparing",
        "prepared",
        "homing",
        "homed",
        "done",
    ], "should have notified all state transitions"

    for check in notified:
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
