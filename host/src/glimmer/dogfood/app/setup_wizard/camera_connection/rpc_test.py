# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Ok, is_err
from glimmer.dogfood.app import service_context
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.singleton import MemoryStore

from . import model as m
from .machine import IMachine, create_machine_stub
from .rpc import Check, Controller
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest_asyncio.fixture
async def client(
    machine: IMachine,
    settings_service: settingspkg.Service,
) -> AsyncGenerator[rpc.TestClient]:
    service = Service(
        machine=machine,
        store=MemoryStore(m.Check()),
        settings=settings_service,
    )
    controller = Controller(
        ctx=service_context.create_passthrough(service),
        ro_ctx=service_context.create_passthrough(service),
    )

    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    response = await client.call("camera_connection.get", result_type=Check)
    assert isinstance(response, Check)
    assert response.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
    settings_service: settingspkg.Service,
):
    # Tests the flow where the machine hasn't been homed before.
    check = await client.call("camera_connection.get", result_type=Check)
    assert check.state == "initial", "should be at the initial state, since it hasn't been started"

    check = await client.call("camera_connection.start", result_type=Check)

    assert check.state == "not_connected", "should start out as not connected"
    assert check.top_device is None
    assert is_err(check.top_status)
    assert check.bottom_device is None
    assert is_err(check.bottom_status)

    # Connect to top camera only
    pstub.method(machine.connect_top_camera).return_value = Ok("stub top connection")

    check = await client.call(
        "camera_connection.connect",
        params=dict(
            top_device="/example/top",
            bottom_device=None,
        ),
        result_type=Check,
    )

    assert check.state == "not_connected", "should still be not connected since the bottom camera did not connect"

    assert check.top_device == "/example/top"
    assert check.top_status == Ok("stub top connection")
    assert check.bottom_device is None
    assert is_err(check.bottom_status)

    # Connect to bottom camera, too.
    pstub.method(machine.connect_bottom_camera).return_value = Ok("stub bottom connection")

    check = await client.call(
        "camera_connection.connect",
        params=dict(
            top_device="/example/top",
            bottom_device="/example/bottom",
        ),
        result_type=Check,
    )

    assert check.state == "connected"
    assert check.top_device == "/example/top"
    assert check.top_status == Ok("stub top connection")
    assert check.bottom_device == "/example/bottom"
    assert check.bottom_status == Ok("stub bottom connection")

    # Confirm

    check = await client.call("camera_connection.confirm", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed"

    # Check saved settings
    settings = settings_service.simplified()
    assert settings.top_camera_device == "/example/top"
    assert settings.bottom_camera_device == "/example/bottom"

    # Check notifications
    notified = list(unique_justseen(client.notifications.of_type(type=Check), key=lambda c: c.state))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "initial",
        "not_connected",
        "connecting",
        "not_connected",
        "connecting",
        "connected",
        "done",
    ], "should have notified all state transitions"

    for check in notified:
        generated_output.save_numbered(check.state, check)
