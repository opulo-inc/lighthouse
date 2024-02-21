# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Vision stream proof of concept.

Demonstrates streaming application-generated images, satisfying Glimmer's need
to send the results of machine vision scripts to the user.

To run:

    cd ./vignettes
    hatch run vision-stream
"""

import asyncio
import contextlib
import functools
import importlib.resources
import threading
import time
import uuid

import cv2
from aiohttp import MultipartWriter, web
from cv2.typing import MatLike
from multidict import CIMultiDict

from vignettes.common import AsyncLoopThread, WebAppRunner, color, log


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

    def __init__(self, *, host="0.0.0.0", port=8081, jpeg_quality=80):
        self._stream_app = _StreamApp(host=host, port=port, manager=self)
        self._server_thread = AsyncLoopThread(main=self._stream_app.run)
        self._frame_lock = threading.Lock()
        self.jpeg_quality = jpeg_quality
        self.frame_counter = 0
        self.frame = None

    def start(self):
        self._server_thread.start()

    def stop(self):
        self._server_thread.stop()

    # TODO: update_frame calls _encode_frame which is CPU-bound and blocks the
    # thread that calls it, it may make sense to push that to another thread.

    def update_frame(self, frame: MatLike):
        with self._frame_lock:
            encoded = self._encode_frame(frame)
            self.frame = encoded
            self.frame_counter += 1
            self._stream_app.notify_connections()

    def _encode_frame(self, frame: MatLike):
        _, encoded = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality],
        )
        return encoded.tobytes()


class _StreamApp:
    """aiohttp app for managing stream connections.

    The VisionStreamManager runs this in a separate background thread. It
    accepts incoming connections and keeps track of the so VisionStreamManager
    can notify them of new frames.
    """

    def __init__(self, *, manager: VisionStreamManager, host="0.0.0.0", port=8080):
        self.manager = manager
        self.host = host
        self.port = port
        self.connection_count = 0
        self._connections = set()
        self._loop = None
        self._app = web.Application()
        self._app.add_routes([web.get("/", self._handle_stream_request)])

    async def run(self):
        self._loop = asyncio.get_running_loop()
        runner = WebAppRunner(self._app, host=self.host, port=self.port, name="vision stream")
        await runner()

    def notify_connections(self):
        """Notify all connections that a new frame is ready.

        This can be called from any thread, it schedules the actual notification
        on its own event loop.
        """
        assert self._loop
        asyncio.run_coroutine_threadsafe(self._notify_connections(), self._loop)

    async def _notify_connections(self):
        for conn in self._connections:
            conn.notify()

    async def _handle_stream_request(self, req: web.Request) -> web.StreamResponse:
        self.connection_count += 1

        handler = _StreamHandler(connection_id=self.connection_count, request=req, manager=self.manager)

        self._connections.add(handler)

        try:
            return await handler(req)
        finally:
            self._connections.remove(handler)


class _StreamHandler:
    """aiohttp web handler that handles relaying frames to a single client.

    The VisionStreamManager notifies individual handlers of new frames by
    calling _StreamApp.notify() which, in turn, calls _StreamHandler.notify()
    for each active client.
    """

    headers = CIMultiDict({"Content-Type": "image/jpeg"})

    def __init__(self, connection_id: int, request: web.Request, manager: VisionStreamManager):
        self.id = connection_id
        self.request: web.Request = request
        self.manager: VisionStreamManager = manager
        self._event = asyncio.Event()
        self._last_frame_id = None

    def _dispose(self):
        # Drop references to resources to avoid garbage collection cycles
        self.request = None  # type: ignore
        self.response = None  # type: ignore
        self.manager = None  # type: ignore

    @functools.cached_property
    def peer(self):
        assert self.request.transport is not None
        peername = self.request.transport.get_extra_info("peername")
        return f"{peername[0]}:{peername[1]}"

    @functools.cached_property
    def color(self):
        return color.hsvf_to_hex(self.id / 16)

    @functools.cached_property
    def log_prefix(self):
        return f"[{self.color}]{self.id}[/]"

    def notify(self):
        self._event.set()

    async def __call__(self, req: web.Request) -> web.StreamResponse:
        pre = self.log_prefix
        self.boundary = f"boundary-{uuid.uuid4().hex}"
        resp = self.response = web.StreamResponse(
            status=200,
            reason="OK",
            headers={"Content-Type": f"multipart/x-mixed-replace;boundary={self.boundary}"},
        )

        await resp.prepare(req)

        log(f"{pre} 🞷 Stream to {self.peer} started")

        try:
            with MultipartWriter("image/jpeg", boundary=self.boundary) as writer:
                # Send initial frame.
                await self._send_frame(writer, count=2)

                while True:
                    # Try to send at least 1 frame per second, even if the
                    # event doesn't get set. _send_frame() will avoid
                    # duplicates.
                    with contextlib.suppress(TimeoutError):
                        await asyncio.wait_for(self._event.wait(), timeout=5)
                        self._event.clear()

                    await self._send_frame(writer)

        except asyncio.CancelledError:
            log(f"{pre} 🞷 Cancelled")
            raise

        except ConnectionError:
            # Closed by peer.
            pass

        finally:
            log(f"{pre} 🞷 Connection closed")
            self._dispose()

        return resp

    async def _send_frame(self, writer, count=1):
        if not self.manager.frame:
            return

        frame = self.manager.frame
        frame_no = self.manager.frame_counter

        if id(frame) == self._last_frame_id:
            return

        log(f"{self.log_prefix} 🡲 frame {frame_no} @ {id(frame):x}")

        # Chrome has a silly bug that sometimes requires the frame to
        # be sent twice lol
        for _ in range(count):
            writer.append(self.manager.frame, headers=self.headers)
            await writer.write(self.response, close_boundary=False)

        self._last_frame_id = id(self.manager.frame)


def main():
    files = importlib.resources.files()

    images = [
        cv2.imread(str(files / "images/1.jpg")),
        cv2.imread(str(files / "images/2.jpg")),
        cv2.imread(str(files / "images/3.jpg")),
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
