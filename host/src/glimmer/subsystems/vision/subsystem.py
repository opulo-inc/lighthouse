# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time
from pathlib import Path

from glimmer.common import logging
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.common.threading.looping import LoopingThread
from glimmer.common.web.mjpeg_stream import create_mjpeg_streamer

log = logging.bind(prefix="vision")


def setup_subsystem(context: IAsyncIOServiceContext):
    service = _VisionService()

    context.async_run = service.run
    context.async_start = service.start
    context.async_stop = service.stop

    last_frame = 0

    def test_sender():
        nonlocal last_frame
        last_frame += 1
        frame_num = (last_frame % 3) + 1
        data = Path(f"./{frame_num}.jpg").read_bytes()

        _ = context.call_soon(service.send_frame(data))

        time.sleep(0.2)

    sender_thread = LoopingThread(test_sender)
    sender_thread.start()

    context.listen("on_stop", lambda: sender_thread.stop())


class _VisionService:
    def __init__(self):
        super().__init__()
        self.app, self.runner, self.manager = create_mjpeg_streamer(port=8090)

    async def run(self):
        await self.runner()

    async def start(self):
        _ = await self.runner.ready.wait()

    async def stop(self):
        pass

    async def send_frame(self, frame):
        await self.manager.send_frame(frame)
