# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.result import Err
from glimmer.dogfood.app import service_context
from glimmer.dogfood.common import rpc

from . import model as m
from .rpc import Controller, SaveResponse
from .service import Service


@pytest.fixture
def service(tmp_path: Path) -> Service:
    return Service(path=tmp_path / "settings.toml")


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    controller = Controller(
        ctx=service_context.create_passthrough(service),
        ro_ctx=service_context.create_passthrough(service),
    )

    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_basics(client: rpc.TestClient):
    result = await client.call("settings.get", result_type=m.SimplifiedSettings)

    result.safe_z = 42

    result = await client.call(
        "settings.save",
        dict(settings=result),
        result_type=SaveResponse,
    )

    assert result.settings.safe_z == 42
    assert result.apply_actions.update_pnp is True


@pytest.mark.asyncio
async def test_save_and_apply_ok(client: rpc.TestClient, service: Service):
    result = await client.call("settings.get", result_type=m.SimplifiedSettings)
    result.safe_z = 42

    result = await client.call(
        "settings.save_and_apply",
        dict(settings=result),
        result_type=m.SimplifiedSettings,
    )

    assert result.safe_z == 42

    assert pstub.method(service.applier).was_called


@pytest.mark.asyncio
async def test_save_and_apply_err(client: rpc.TestClient, service: Service):
    result = await client.call("settings.get", result_type=m.SimplifiedSettings)
    result.safe_z = 42

    pstub.method(service.applier).return_value = Err(
        ExceptionGroup("apply errors", (ValueError("example"),)),
    )

    with pytest.RaisesGroup(ValueError, match="apply errors"):
        await client.call(
            "settings.save_and_apply",
            dict(settings=result),
            result_type=m.SimplifiedSettings,
        )
