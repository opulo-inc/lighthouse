# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Machine vision proof of concept.

Demonstrates selecting video sources, capturing frames, running machine vision
scripts, and communicating the output to the user.

This ties together the work done in the video vignette with OpenCV.
"""

import asyncio
import functools
import random
import sys
from pathlib import Path

from aiohttp import web
import cv2
import numpy as np
import watchfiles

from common import (
    AsyncLoopThread,
    log,
    MeasureTime,
    ThreadedRedirectStream,
    ThreadsafeSignal,
    WebAppRunner,
)
from ustreamer_worker import SnapshotFrame, UstreamerWorker
from vision_stream import VisionStreamManager
import script_helpers


TEST_IMAGES = [
    "./images/top-fid-1.png",
    "./images/top-pth-1.png",
    "./images/top-pth-2.png",
    "./images/top-pth-3.png",
    "./images/cap.png",
    "./images/cap2.png",
    "./images/qfp.png",
    "./images/sod.png",
    "./images/soic-2.png",
    "./images/soic.png",
    "./images/sot-23.png",
    "./images/sot-223.png",
    "./images/tssop.png",
    "./images/xtal.png",
]
TEST_FRAMES = {img: cv2.imread(img) for img in TEST_IMAGES}


class VisionScriptManager:
    def __init__(
        self,
        vision_stream: VisionStreamManager,
        top_camera_stream: UstreamerWorker,
        bottom_camera_stream: UstreamerWorker,
    ):
        self.vision_stream = vision_stream
        self.top_camera_stream = top_camera_stream
        self.bottom_camera_stream = bottom_camera_stream
        self._thread = AsyncLoopThread(main=self._run)
        self._rerun_event = ThreadsafeSignal()
        self._run_complete_event = ThreadsafeSignal()
        self._source = "top"
        self._script = "top.py"

    def start(self):
        self._thread.start()

    def stop(self):
        self._thread.stop()

    async def schedule_script_run(self, *, source=None, script=None):
        if source is not None:
            self._source = source

        if script is not None:
            self._script = script

        self._rerun_event.send()
        log(f"script run queued for {self._script}")

        return await self._run_complete_event.once()

    async def _watch_file_changes(self):
        async for changes in watchfiles.awatch("scripts"):
            log("scripts/ changed")
            await self.schedule_script_run()

    async def _watch_rerun_event(self):
        async for _ in self._rerun_event.events():
            self._run_script()

    async def _run(self):
        self._run_script()

        async with asyncio.TaskGroup() as tg:
            tg.create_task(self._watch_rerun_event())
            tg.create_task(self._watch_file_changes())

    def _run_script(self):
        timer = MeasureTime()
        output = f"> script {self._script} with {self._source}:\n"

        with timer:
            if self._source == "top":
                frame = self.top_camera_stream.snapshot()
            elif self._source == "bottom":
                frame = self.bottom_camera_stream.snapshot()
            else:
                frame = TEST_FRAMES[self._source]

            if isinstance(frame, SnapshotFrame):
                frame = frame.decode()

        output += f"> frame capture took {timer.elapsed:0.3f}s\n"

        if frame is None:
            log(f"source {self._source} invalid or not ready")
            self._run_complete_event.send(f"source {self._source} invalid or not ready")
            return

        try:
            with timer, sys.stdout as cap:
                self._run_script_unsafe(frame)

            output += f"> execution took {timer.elapsed:0.3f}s\n\n"
            output += cap.getvalue()  # type: ignore

        except Exception as exc:
            output += f"> script failed with: {exc}"

        log(f"script output:\n{output}")
        self._run_complete_event.send(output)

    def _run_script_unsafe(self, frame):
        script_module = script_helpers.load_script_from_file(
            Path("scripts") / self._script
        )
        script_func = script_helpers.first_function(script_module)

        result = script_func(frame)

        self.vision_stream.update_frame(result)


class VisionApp:
    """aiohttp server that handles serving the vision user interface"""

    def __init__(self, script_manager: VisionScriptManager):
        self.script_manager = script_manager
        self.app = web.Application()
        self.app.add_routes(
            [
                web.post("/select-source", self.handle_select_source),
                web.post("/run-script", self.handle_run_script),
                web.get(
                    "/", functools.partial(self.handle_static, "static/index.html")
                ),
                web.static("/static", Path("./static")),
                web.static("/images", Path("./images")),
            ]
        )

    async def handle_static(self, path, request):
        return web.FileResponse(Path(path))

    vision_source: str = "top"
    vision_script: str = "top.py"

    async def handle_select_source(self, request):
        data = await request.json()
        self.vision_source = data.get("source", self.vision_source)

        if self.vision_source == "top":
            preview_url = self.script_manager.top_camera_stream.stream_url
        elif self.vision_source == "bottom":
            preview_url = self.script_manager.bottom_camera_stream.stream_url
        else:
            self.vision_source = random.choice(TEST_IMAGES)
            preview_url = self.vision_source

        return web.json_response(dict(preview_url=preview_url))

    async def handle_run_script(self, request):
        data = await request.json()
        self.vision_script = data.get("script", self.vision_script)

        if self.script_manager is None:
            return web.json_response(dict(output="Script manager not running"))

        output = await self.script_manager.schedule_script_run(
            source=self.vision_source, script=self.vision_script
        )

        return web.json_response(dict(output=output))


async def async_main():
    log("starting cameras...")
    top_camera_stream = UstreamerWorker.create("/dev/video0", port=9001)
    await top_camera_stream.start()
    bottom_camera_stream = UstreamerWorker.create("/dev/video2", port=9002)
    await bottom_camera_stream.start()

    log("starting vision stream...")
    vision_stream_manager = VisionStreamManager()
    vision_stream_manager.start()

    log("starting script manager...")
    script_manager = VisionScriptManager(
        vision_stream_manager, top_camera_stream, bottom_camera_stream
    )
    script_manager.start()

    log("starting vision app...")
    vision_app = VisionApp(script_manager)
    vision_app_thread = AsyncLoopThread(
        main=WebAppRunner(vision_app.app, name="vision app")
    )
    vision_app_thread.start()

    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(top_camera_stream.run())
            tg.create_task(bottom_camera_stream.run())

    except (KeyboardInterrupt, asyncio.CancelledError):
        log("interrupted")

    finally:
        log("cleaning up workers...")
        vision_app_thread.stop()
        script_manager.stop()
        vision_stream_manager.stop()

        await asyncio.gather(top_camera_stream.stop(), bottom_camera_stream.stop())


def main(*args):
    # Used by ScriptManager to capture the output from vision scripts
    sys.stdout = ThreadedRedirectStream(sys.stdout)

    asyncio.run(async_main())

    log("okay, bye!")


if __name__ == "__main__":
    main()
