# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Vision stream proof of concept.

Demonstrates streaming application-generated images, satisfying Glimmer's need
to send the results of machine vision scripts to the user.

To run:

    python3 -m pip install requirements.txt
    python3 vision_stream.py
"""


import asyncio
import time
import uuid
from pathlib import Path

import cv2
import numpy as np
from aiohttp import MultipartWriter, web
from cv2.typing import MatLike
from multidict import CIMultiDict

from helpers import AsyncLoopThread, Notifier, log


class VisionStreamManager:
    """Manages hosting an MJPEG stream created from application-generated
    images.

    This is specifically designed for machine vision. Whenever the application
    processes an image using machine vision, it can use this to show that image
    to the user.

    The application must call start() to kickoff the serving thread, after
    which it can call update_frame() from any thread to send new images to any
    connected clients.
    """

    def __init__(self):
        self._server_thread = AsyncLoopThread()
        self._stream_app = _VisionStreamApp(self._wait_frame)
        self._frame_ready = Notifier(self._server_thread.loop)
        self.frame = None

    def start(self):
        self._server_thread.start(self._stream_app.run)

    def stop(self):
        self._server_thread.stop()

    # TODO: update_frame is CPU-bound and blocks the thread that calls it.
    # We'll probably need to make it an async function and push encode_frame
    # into a thread.

    def update_frame(self, frame: MatLike):
        self.frame = self._encode_frame(frame)
        self._frame_ready()

    def _encode_frame(self, frame: MatLike):
        _, encoded = cv2.imencode(".jpg", frame)
        return encoded.tobytes()

    async def _wait_frame(self) -> bytes:
        await self._frame_ready.wait()
        assert self.frame is not None
        return self.frame


class _VisionStreamApp:
    """aiohttp server that handles serving an MJPEG stream."""

    def __init__(self, wait_frame, host="0.0.0.0", port=8080):
        self.host = host
        self.port = port
        self._wait_frame = wait_frame

    async def run(self):
        log("enter")

        app = web.Application()
        app.add_routes([web.get("/", self._handle_req)])

        runner = web.AppRunner(app, handle_signals=False)
        await runner.setup()

        try:
            site = web.TCPSite(runner, self.host, self.port, shutdown_timeout=1)
            await site.start()

            log(f"serving on {site.name}")

            while True:
                await asyncio.sleep(3600)

        finally:
            await runner.cleanup()
            log("exit")

    async def _handle_req(self, req: web.Request):
        boundary = f"boundary-{uuid.uuid4().hex}"
        resp = web.StreamResponse(
            status=200,
            reason="OK",
            headers={
                "Content-Type": "multipart/x-mixed-replace;boundary={}".format(boundary)
            },
        )
        headers = CIMultiDict({"Content-Type": "image/jpeg"})

        await resp.prepare(req)

        log(f"connected ({req.remote})")

        try:
            while True:
                frame = await self._wait_frame()
                log(f"frame ready, sending ({req.remote})")

                with MultipartWriter("image/jpeg", boundary=boundary) as writer:
                    writer.append(frame, headers=headers)
                    await writer.write(resp, close_boundary=False)

        except ConnectionError:
            log(f"connection closed by remote ({req.remote})")
            pass

        log(f"connection ended ({req.remote})")

        return resp


def main():
    images = [
        cv2.imdecode(
            np.asarray(bytearray(Path("./resources/1.jpg").read_bytes())),
            cv2.IMREAD_COLOR,
        ),
        cv2.imdecode(
            np.asarray(bytearray(Path("./resources/2.jpg").read_bytes())),
            cv2.IMREAD_COLOR,
        ),
        cv2.imdecode(
            np.asarray(bytearray(Path("./resources/3.jpg").read_bytes())),
            cv2.IMREAD_COLOR,
        ),
    ]

    manager = VisionStreamManager()
    manager.start()

    try:
        index = 0
        while True:
            time.sleep(0.5)
            manager.update_frame(images[index % len(images)])
            index += 1
            log(f"updated frame to image {index}")

    except KeyboardInterrupt:
        log("interrupted")
        manager.stop()

    log("shutdown gracefully")


if __name__ == "__main__":
    main()
