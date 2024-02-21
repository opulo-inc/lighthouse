# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Machine vision proof of concept.

This ties together the work done in the video vignette with OpenCV and
demonstrates selecting from multiple video sources, capturing frames, running
machine vision scripts, and communicating the output to the user.

This works by running several threads:
- The main thread starts and wrangles the other threads.
- Two threads to run ustreamer to capture and stream video from both webcams.
  These threads are implicitly created by asyncio.subprocess initiated on the
  main thread's event loop.
- One thread runs the vision stream, which is used to show output images to the
  user.
- The VisionScriptRunnerManager creates a thread for the VisionScriptRunner.
  Calls to run_script() queue up on this thread, and the VisionScriptRunner
  handles actually doing the work- including snapshotting the video feeds,
  running the vision script, and pushing the output image to the vision stream.
- Finally, one thread runs the VisionApp that handles serving the webpage and
  mapping web requests to actions on the ScriptManager.
"""

import asyncio
import functools
import importlib.resources
import random
import sys
from typing import cast

import cv2
from aiohttp import web

from vignettes.common import AsyncLoopThread, MeasureTime, ThreadedRedirectStream, WebAppRunner, log
from vignettes.control.concurrency import dispatcher
from vignettes.video.ustreamer_worker import SnapshotFrame, UstreamerWorker

from . import script_helpers
from .vision_stream import VisionStreamManager

FILES = importlib.resources.files()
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
TEST_FRAMES = {img: cv2.imread(str(FILES / img)) for img in TEST_IMAGES}


class VisionScriptError(Exception):
    pass


class VisionScriptRunner:
    def __init__(
        self,
        vision_stream: VisionStreamManager,
        top_camera_stream: UstreamerWorker,
        bottom_camera_stream: UstreamerWorker,
    ):
        self.vision_stream = vision_stream
        self.top_camera_stream = top_camera_stream
        self.bottom_camera_stream = bottom_camera_stream

    def run(self, source, script):
        log(f"Running {script} against {source}...")

        timer = MeasureTime()
        output = f"> Running script {script} with {source}:\n"

        with timer:
            frame = self._capture_source(source)

        output += f"> frame capture took {timer.elapsed:0.3f}s\n"

        if frame is None:
            msg = f"source {source} invalid or not ready"
            log(msg)
            raise VisionScriptError(msg)

        try:
            with timer, sys.stdout as cap:
                script_func = self._load_script(script)
                result = script_func(frame)

                self.vision_stream.update_frame(result)

            output += f"> execution took {timer.elapsed:0.3f}s\n\n"
            output += cap.getvalue()  # type: ignore

        except Exception as exc:  # noqa: BLE001
            output += f"> script failed with: {exc}"

        log(f"script output:\n{output}")
        return output

    def _capture_source(self, source: str):
        if source == "top":
            frame = self.top_camera_stream.snapshot()
        elif source == "bottom":
            frame = self.bottom_camera_stream.snapshot()
        else:
            frame = TEST_FRAMES[source]

        if isinstance(frame, SnapshotFrame):
            frame = frame.decode()  # type: ignore

        return frame

    def _load_script(self, script: str):
        script_file = str(FILES / "scripts" / script)
        script_module = script_helpers.load_script_from_file(script_file)
        script_func = script_helpers.first_function(script_module)
        return script_func


class VisionScriptRunnerManager:
    def __init__(
        self,
        vision_stream: VisionStreamManager,
        top_camera_stream: UstreamerWorker,
        bottom_camera_stream: UstreamerWorker,
    ):
        self._runner = VisionScriptRunner(
            vision_stream,
            top_camera_stream,
            bottom_camera_stream,
        )
        self._dispatcher = dispatcher.SequentialDispatcher()
        self._thread = dispatcher.create_dispatcher_thread(
            self._dispatcher,
            name="vision-script-manager",
            debug=True,
        )
        self._runner_proxy = dispatcher.DeferredObjectProxy(
            self._runner,
            self._dispatcher,
        )

    def start(self):
        self._thread.start()

    def stop(self):
        self._thread.stop()

    @property
    def runner(self) -> VisionScriptRunner:
        return cast(VisionScriptRunner, self._runner_proxy)

    @property
    def vision_stream(self) -> VisionStreamManager:
        return self._runner.vision_stream

    @property
    def top_camera_stream(self) -> UstreamerWorker:
        return self._runner.top_camera_stream

    @property
    def bottom_camera_stream(self) -> UstreamerWorker:
        return self._runner.bottom_camera_stream

    def run_script(self, *, source: str, script: str):
        """Runs the given vision script against the given source.

        This is threadsafe & intended to be called from other threads, as it
        schedules the script execution on the VisionScriptManager's thread.

        This can be awaited to wait for the script to run and get the script's
        output.
        """
        return self.runner.run.promise(source=source, script=script)


class VisionApp:
    """aiohttp server that handles serving the vision user interface"""

    def __init__(self, script_manager: VisionScriptRunnerManager):
        self.script_manager = script_manager
        self.app = web.Application()
        self.app.add_routes(
            [
                web.post("/select-source", self.handle_select_source),
                web.post("/run-script", self.handle_run_script),
                web.get("/", functools.partial(self.handle_static, "static/index.html")),
                web.static("/static", str(FILES / "static")),
                web.static("/images", str(FILES / "images")),
            ]
        )

    async def handle_static(self, path, request):
        return web.FileResponse(str(FILES / path))

    async def handle_select_source(self, request):
        """Used by the client to switch the source view. Returns the proper
        preview URL for the given source."""
        data = await request.json()
        source = data.get("source")

        if source == "top":
            preview_url = self.script_manager.top_camera_stream.stream_url
        elif source == "bottom":
            preview_url = self.script_manager.bottom_camera_stream.stream_url
        else:
            source = random.choice(TEST_IMAGES)
            preview_url = source

        return web.json_response(dict(preview_url=preview_url))

    async def handle_run_script(self, request):
        """Handles requests from the client to run a script against a given
        source."""
        data = await request.json()
        source = data.get("source")
        script = data.get("script")

        if self.script_manager is None:
            return web.json_response(dict(output="Script manager not running"))

        output = await self.script_manager.run_script(source=source, script=script)

        return web.json_response(dict(output=output))


async def async_main():
    log("starting cameras...")
    top_camera_stream = UstreamerWorker.create("/dev/video0", port=9001)
    bottom_camera_stream = UstreamerWorker.create("/dev/video2", port=9002)

    await asyncio.gather(top_camera_stream.start(), bottom_camera_stream.start())

    log("starting vision stream...")
    vision_stream_manager = VisionStreamManager()
    vision_stream_manager.start()

    log("starting script manager...")
    script_manager = VisionScriptRunnerManager(
        vision_stream_manager,
        top_camera_stream,
        bottom_camera_stream,
    )
    script_manager.start()

    log("starting vision app...")
    vision_app = VisionApp(script_manager)
    vision_app_thread = AsyncLoopThread(main=WebAppRunner(vision_app.app, name="vision app"))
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
