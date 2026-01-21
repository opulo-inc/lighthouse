# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest
import pytest_asyncio
from aiohttp import web
from aiohttp.test_utils import TestClient
from pytest_aiohttp import AiohttpClient
from ulid import ULID

from glimmer.common import canvas2d

from .manager import Manager
from .web import Handlers


@pytest.fixture
def manager(tmp_path: Path):
    manager = Manager(root=tmp_path, max_in_memory=1)
    return manager


@pytest_asyncio.fixture
async def client(manager: Manager, aiohttp_client: AiohttpClient) -> TestClient:
    handlers = Handlers(manager=manager)
    app = web.Application()
    app.add_routes(handlers.routes())
    client = await aiohttp_client(app)
    return client


@pytest.mark.asyncio
async def test_basics(manager: Manager, client: TestClient):
    # Check the image list, it should be empty
    resp = await client.get("/managed-images")
    assert resp.status == 200
    data = await resp.json()
    assert data == {}, "no images, so should be empty"

    # Add an image, since it's the first one it should remain in memory.
    img1 = canvas2d.ImageBitmap.create(10, 10)
    img1_bytes = img1.encode("png")
    ref1 = manager.add(img1)

    resp = await client.get(f"/managed-images/{ref1.ulid!s}")
    assert resp.status == 200
    assert await resp.read() == img1_bytes, "should be exactly the same image data"

    # Add another, this should evict the first to disk.
    img2 = canvas2d.ImageBitmap.create(20, 20)
    img2_bytes = img2.encode("png")
    ref2 = manager.add(img2)

    # Check the image list, it should list the first as on disk, the second as in memory.
    resp = await (await client.get("/managed-images")).json()
    assert resp == {
        str(ref1.ulid): "disk",
        str(ref2.ulid): "memory",
    }

    # Fetch both images, they should match the original data, regardless of it they come from disk or memory.
    resp1 = await client.get(f"/managed-images/{ref1.ulid!s}")
    assert resp1.status == 200
    assert await resp1.read() == img1_bytes, "should be exactly the same image data"

    resp2 = await client.get(f"/managed-images/{ref2.ulid!s}")
    assert resp2.status == 200
    assert await resp2.read() == img2_bytes, "should be exactly the same image data"


@pytest.mark.asyncio
async def test_errors(manager: Manager, client: TestClient):
    # Try to read with in invalid ULID
    resp = await client.get("/managed-images/null")
    assert resp.status == 400

    # Try to read with a valid, but non-existent ULID
    ulid = ULID()
    resp = await client.get(f"/managed-images/{ulid!s}")
    assert resp.status == 404
