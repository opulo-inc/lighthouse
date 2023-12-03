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
import time
from pathlib import Path

from aiohttp import web
import cv2
import watchfiles

from common import (
    AsyncLoopThread,
    log,
    ThreadedRedirectStream,
    ThreadsafeSignal,
    WebAppRunner,
)
import vision_stream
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
TEST_FRAME = TEST_FRAMES[TEST_IMAGES[0]]


class VisionScriptManager:
    vision_stream: vision_stream.VisionStreamManager

    def __init__(self):
        self._thread = AsyncLoopThread(main=self._run)
        self._rerun_event = ThreadsafeSignal()
        self._run_complete_event = ThreadsafeSignal()
        self._script = "bottom.py"

    def start(self):
        self._thread.start()

    def stop(self):
        self._thread.stop()

    async def schedule_script_run(self, script=None):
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
            log(f"running script {self._script}")
            self._run_script()
            log("done running user code")

    async def _run(self):
        self._run_script()

        async with asyncio.TaskGroup() as tg:
            tg.create_task(self._watch_rerun_event())
            tg.create_task(self._watch_file_changes())

    def _run_script(self):
        output = ""

        try:
            with sys.stdout as cap:
                self._run_script_unsafe()
                output = cap.getvalue()  # type: ignore
        except Exception as exc:
            output = f"Script failed with: {exc}"

        log(f"Script output:\n{output}")
        self._run_complete_event.send(output)

    def _run_script_unsafe(self):
        script_module = script_helpers.load_script_from_file(
            Path("scripts") / self._script
        )
        script_func = script_helpers.first_function(script_module)

        result = script_func(TEST_FRAME)

        self.vision_stream.update_frame(result)


class VisionApp:
    """aiohttp server that handles serving the vision user interface"""

    script_manager: VisionScriptManager | None = None

    def __init__(self):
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

    async def handle_select_source(self, request):
        global TEST_FRAME

        data = await request.json()
        source = data["source"]
        image = ""
        script = "top.py"

        if source == "top":
            image = "./images/top-fid-1.png"
            script = "top.py"
        elif source == "bottom":
            image = "./images/sot-223.png"
            script = "bottom.py"
        else:
            image = random.choice(TEST_IMAGES)

        TEST_FRAME = TEST_FRAMES[image]

        return web.json_response(dict(preview_url=image, script=script))

    async def handle_run_script(self, request):
        data = await request.json()
        script = data.get("script", "bottom.py")

        if self.script_manager is None:
            return web.json_response(dict(output="Script manager not running"))

        output = await self.script_manager.schedule_script_run(script=script)

        return web.json_response(dict(output=output))


def main(*args):
    sys.stdout = ThreadedRedirectStream(sys.stdout)

    log("starting vision stream...")
    vision_stream_manager = vision_stream.VisionStreamManager()
    vision_stream_manager.start()

    log("starting script manager...")
    script_manager = VisionScriptManager()
    script_manager.vision_stream = vision_stream_manager
    script_manager.start()

    log("starting vision app...")
    vision_app = VisionApp()
    vision_app.script_manager = script_manager
    vision_app_thread = AsyncLoopThread(
        main=WebAppRunner(vision_app.app, name="vision app")
    )
    vision_app_thread.start()

    try:
        while True:
            # log(".")
            time.sleep(1)

    except KeyboardInterrupt:
        log("interruptted, shutting down")

    finally:
        vision_app_thread.stop()
        script_manager.stop()
        vision_stream_manager.stop()

    log("okay, bye!")


if __name__ == "__main__":
    main()
