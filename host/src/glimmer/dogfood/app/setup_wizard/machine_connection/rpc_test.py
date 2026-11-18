# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app import settings
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from .machine import IMachine, create_machine_stub
from .rpc import Check, Controller
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub(connected=False)


@pytest_asyncio.fixture
async def client(
    machine: IMachine,
    settings_service: settings.Service,
    autoconfig_service: settings.Autoconfig,
) -> AsyncGenerator[rpc.TestClient]:
    service = Service(
        machine=machine,
        settings=settings_service,
        autoconfig=autoconfig_service,
    )

    rpcsvc = rpc.ServiceStub()
    rpcsvc.register(Controller(rpcsvc=rpcsvc, svc=service))

    async with rpc.create_test_client(rpcsvc) as client:
        service.reset()
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    response = await client.call("setup_wizard.machine_connection.get", result_type=Check)
    assert isinstance(response, Check)
    assert response.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
    settings_service: settings.Service,
):
    # Tests the flow where the machine hasn't been homed before.
    check = await client.call("setup_wizard.machine_connection.get", result_type=Check)
    assert check.state == "initial", "should be at the initial state, since it hasn't been started"

    check = await client.call("setup_wizard.machine_connection.start", result_type=Check)

    assert check.state == "not_connected", "should start out as not connected"
    assert check.result is None
    assert check.port is None

    # Attempt to connect with explicit port
    pstub.method(machine.connect).return_value = Ok("stub connection")

    check = await client.call(
        "setup_wizard.machine_connection.connect",
        params=dict(port="/example/serial"),
        result_type=Check,
    )

    assert check.state == "connected"
    assert check.port == "/example/serial"
    assert isinstance(check.result, Ok)
    assert check.result.value == "stub connection"

    # Confirm

    check = await client.call("setup_wizard.machine_connection.confirm", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed"

    # Check saved settings
    settings = settings_service.simplified()
    assert settings.serial_port == "/example/serial"

    # Check notifications
    notified = list(unique_justseen(client.notifications.of_type(type=Check), key=lambda c: c.state))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "initial",
        "not_connected",
        "connecting",
        "connected",
        "done",
    ], "should have notified all state transitions"

    for check in notified:
        generated_output.save_numbered(check.state, check)


@pytest.mark.asyncio
async def test_error_and_retry(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    pstub.method(machine.connect).return_value = Err(RuntimeError("connection failed"))

    await client.call("setup_wizard.machine_connection.start", result_type=Check)

    # Initial attempt that fails
    check = await client.call(
        "setup_wizard.machine_connection.connect",
        params=dict(port=None),
        result_type=Check,
    )

    assert check.state == "not_connected"
    assert isinstance(check.result, Err)
    assert check.result.error.string == "connection failed"
    assert check.port is None
    generated_output.save("failed", check)

    # Retry that succeeds
    pstub.method(machine.connect).return_value = Ok("connected")

    check = await client.call(
        "setup_wizard.machine_connection.connect",
        params=dict(port="123"),
        result_type=Check,
    )

    assert check.state == "connected"
    assert isinstance(check.result, Ok)
    assert check.port == "123"

    # Confirm
    check = await client.call("setup_wizard.machine_connection.confirm", result_type=Check)
    assert check.state == "done"
    assert check.outcome == "completed"


@pytest.mark.asyncio
async def test_already_connected(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    pstub.method(machine.connection_status).return_value = Ok("already connected")

    await client.call("setup_wizard.machine_connection.start", result_type=Check)

    check = await client.call("setup_wizard.machine_connection.get", result_type=Check)
    assert check.state == "connected"
    assert isinstance(check.result, Ok)
    assert check.result.value == "already connected"

    generated_output.save("already_connected", check)
