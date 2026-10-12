# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common.itertools_ext import unique_justseen
from glimmer.dogfood.app import service_context
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.singleton import MemoryStore

from . import model as m
from .rpc import Check, Controller
from .service import Service


@pytest_asyncio.fixture
async def client(
    settings_service: settingspkg.Service,
) -> AsyncGenerator[rpc.TestClient]:
    service = Service(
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
    response = await client.call("basic_settings.get", result_type=Check)
    assert isinstance(response, Check)
    assert response.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
    settings_service: settingspkg.Service,
):
    # Tests the flow where the machine hasn't been homed before.
    check = await client.call("basic_settings.get", result_type=Check)
    assert check.state == "initial", "should be at the initial state, since it hasn't been started"

    check = await client.call("basic_settings.start", result_type=Check)

    assert check.state == "select_version", "should start with select version prompt"
    assert check.version is None
    assert check.versions == ("v2", "v3", "v4", "v4_1", "latest")

    # Select v4

    check = await client.call("basic_settings.select_version", params=dict(version="v4"), result_type=Check)
    assert check.state == "modify_settings"
    assert check.version == "v4"

    # NOTE: This is brittle, if we change the v4 settings this will break the test.
    assert settings_service.simplified().workplane_z == 4.5, (
        "should have updated the settings service after selecting a version"
    )

    # Confirm

    check = await client.call("basic_settings.confirm", result_type=Check)

    assert check.state == "done"
    assert check.outcome == "completed"

    # Check notifications
    notified = list(unique_justseen(client.notifications.of_type(type=Check), key=lambda c: c.state))
    notified_states = [c.state for c in notified]

    assert notified_states == [
        "initial",
        "select_version",
        "modify_settings",
        "done",
    ], "should have notified all state transitions"

    for check in notified:
        generated_output.save_numbered(check.state, check)
