# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import aiohttp
import pytest

from glimmer.cameraio.types import CameraConfig
from glimmer.common.threading import promise

from .virtual_streamer import VirtualStreamer


def test_constructor():
    config = CameraConfig(type="virtual", port=4242)
    streamer = VirtualStreamer("test", config)

    assert streamer.name == "test"
    assert not streamer.is_streaming()
    assert streamer.error() is None
    assert streamer.stream_url() == "http://0.0.0.0:4242/stream"
    assert streamer.snapshot_url() == "http://0.0.0.0:4242/snapshot"


@pytest.mark.asyncio
async def test_start_stop():
    config = CameraConfig(type="virtual", port=4242)
    streamer = VirtualStreamer("test", config)

    streamer.start()
    assert streamer.is_streaming()
    assert not streamer.error()

    ss_url = streamer.snapshot_url().replace("0.0.0.0", "localhost")

    async with aiohttp.ClientSession() as session, session.get(ss_url) as resp:
        assert resp.status == 200

    streamer.stop()
    assert not streamer.is_streaming()
    assert isinstance(streamer.error(), promise.CancelledError)
