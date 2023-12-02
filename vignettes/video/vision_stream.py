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

import cv2
from aiohttp import MultipartWriter, web
from cv2.typing import MatLike
from multidict import CIMultiDict

from helpers import AsyncLoopThread, Notifier, WebAppRunner, log, BroadcastEvent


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

    def __init__(self, *, host="0.0.0.0", port=8081):
        self._stream_app = VisionStreamApp(
            wait_frame=self._wait_frame, host=host, port=port
        )
        self._server_thread = AsyncLoopThread(main=self._stream_app.run)
        self._frame_ready = Notifier(self._server_thread.loop)
        self.frame = None

    def start(self):
        self._server_thread.start()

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


class VisionStreamApp:
    """aiohttp server that handles serving an MJPEG stream."""

    def __init__(self, *, wait_frame, host="0.0.0.0", port=8080):
        self.host = host
        self.port = port
        self._wait_frame = wait_frame
        self._frame = None
        self._frame_ready = BroadcastEvent()
        self._app = web.Application()
        self._app.add_routes([web.get("/", self._handle_req)])

    async def run(self):
        runner = WebAppRunner(self._app, host=self.host, port=self.port)
        async with asyncio.TaskGroup() as tg:
            tg.create_task(runner())
            tg.create_task(self._frame_task())

    async def _frame_task(self):
        while True:
            self._frame = await self._wait_frame()
            self._frame_ready.set()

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

        assert req.transport
        peer = req.transport.get_extra_info("peername")
        peer = f"{peer[0]}:{peer[1]}"

        log(f"connected ({peer})")

        listener = self._frame_ready.listen()

        try:
            if self._frame is not None:
                log("sending initial frame")
                await self._send_frame(resp, headers, boundary, self._frame)
                await self._send_frame(resp, headers, boundary, self._frame)

            while True:
                await listener
                log(f"frame ready, sending ({peer})")

                await self._send_frame(resp, headers, boundary, self._frame)
                # Chrome has a silly bug that sometimes requires the frame to
                # be sent twice lol
                await self._send_frame(resp, headers, boundary, self._frame)

                await asyncio.sleep(0)

        except ConnectionError:
            log(f"connection closed by remote ({peer})")
            pass

        listener.remove()

        log(f"connection ended ({peer})")

        return resp

    async def _send_frame(self, resp, headers, boundary, frame):
        with MultipartWriter("image/jpeg", boundary=boundary) as writer:
            writer.append(frame, headers=headers)
            await writer.write(resp, close_boundary=False)


def main():
    images = [
        cv2.imread("./resources/1.jpg"),
        cv2.imread("./resources/2.jpg"),
        cv2.imread("./resources/3.jpg"),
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
