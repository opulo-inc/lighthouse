# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
import tomlkit

from glimmer.common import resources
from glimmer.dogfood.app import service_context
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from .rpc import Controller, ProjectsList
from .service import Service


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[rpc.TestClient]:
    service = Service.create_with_memory_storage()
    controller = Controller(
        ctx=service_context.create_passthrough(service),
        ro_ctx=service_context.create_passthrough(service),
    )

    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_basics(client: rpc.TestClient):
    resp = await client.call("projects.list", result_type=ProjectsList)
    assert resp.items == []

    await client.call("projects.create", dict(name="example-job"))

    resp = await client.call("projects.list", result_type=ProjectsList)
    assert resp.items == ["example-job"]

    await client.call("projects.rename", dict(name="example-job", new_name="renamed-job"))

    resp = await client.call("projects.list", result_type=ProjectsList)
    assert resp.items == ["renamed-job"]

    await client.call("projects.duplicate", dict(name="renamed-job", new_name="duplicated-job"))

    resp = await client.call("projects.list", result_type=ProjectsList)
    assert resp.items == ["renamed-job", "duplicated-job"]

    await client.call("projects.delete", dict(name="renamed-job"))

    resp = await client.call("projects.list", result_type=ProjectsList)
    assert resp.items == ["duplicated-job"]


@pytest.mark.asyncio
async def test_import_export_toml(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    example_job_toml = resources.read_text("roundtrip-job.toml")
    await client.call("projects.import_toml", dict(name="imported-job", src=example_job_toml))

    assert (await client.call("projects.list", result_type=ProjectsList)).items == ["imported-job"]

    exported_toml = await client.call("projects.export_toml", dict(name="imported-job"))
    assert tomlkit.loads(exported_toml).unwrap() == tomlkit.loads(example_job_toml).unwrap()
