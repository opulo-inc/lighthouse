# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Basic Python-based MJPEG streamer used primarily to send host-generated images to the client.

This implementation isn't intended for high-framerate/high-throughput streaming, as doing all this in Python is
comparatively slow. The actual cameras are streamed using ustreamer.
"""

from __future__ import annotations

import asyncio
import contextlib
import functools
import uuid

from aiohttp import MultipartWriter, web
from multidict import CIMultiDict

from glimmer.common import color, logging
from glimmer.common.web.runner import WebAppRunner

log = logging.bind(prefix="mjpeg")


def create_mjpeg_streamer(port=8090):
    app = web.Application()
    manager = MJPEGStreamManager()

    _ = app.add_routes(
        [
            web.get("/stream", manager.handle_request),
        ]
    )

    runner = WebAppRunner(app, log=log, port=port)

    return app, runner, manager


class MJPEGStreamManager:
    """manages streaming a single MJPEG feed to multiple clients."""

    def __init__(self):
        super().__init__()
        self.frame_counter = 0
        self.frame = None
        self._connections: set[MJPEGStreamHandler] = set()
        self._next_id = 0

    async def send_frame(self, frame: bytes | memoryview):
        """Sends a new frame to all connections.

        Note: this must be called within the asyncio event loop, and the frame's data must stay valid until the next
        call to send_frame().
        """
        self.frame = memoryview(frame)
        self.frame_counter += 1

        for conn in self._connections:
            conn.notify(frame, self.frame_counter)

    async def handle_request(self, req: web.Request):
        self._next_id += 1

        handler = MJPEGStreamHandler(
            connection_id=self._next_id,
            request=req,
            initial_frame=self.frame,
            initial_frame_number=self.frame_counter,
        )
        self._connections.add(handler)

        try:
            return await handler(req)
        finally:
            self._connections.remove(handler)


class MJPEGStreamHandler:
    """aiohttp web handler that handles relaying MJPEG frames to a single client."""

    headers = CIMultiDict({"Content-Type": "image/jpeg"})

    def __init__(
        self,
        connection_id: int,
        request: web.Request,
        initial_frame: bytes | memoryview | None = None,
        initial_frame_number: int = 0,
    ):
        super().__init__()
        self.id = connection_id
        self.request: web.Request = request
        self.boundary = f"boundary-{uuid.uuid4().hex}"
        self.response = None

        self._event = asyncio.Event()
        self._frame = initial_frame
        self._frame_num = initial_frame_number

        log_color = color.hsvf_to_hex(self.id / 16)
        self._log = logging.bind(prefix=f"[{log_color}]{self.id}[/]")

    def dispose(self):
        # Drop references to resources to avoid garbage collection cycles
        del self.request, self.response

    @functools.cached_property
    def peer(self):
        assert self.request.transport is not None
        peername = self.request.transport.get_extra_info("peername")
        return f"{peername[0]}:{peername[1]}"

    def notify(self, frame, frame_num):
        self._frame = frame
        self._frame_num = frame_num
        self._event.set()

    async def __call__(self, req: web.Request) -> web.StreamResponse:
        resp = self.response = web.StreamResponse(
            status=200,
            reason="OK",
            headers={"Content-Type": f"multipart/x-mixed-replace;boundary={self.boundary}"},
        )

        _ = await resp.prepare(req)

        self._log.info(f"streaming to {self.peer} started")

        try:
            # Send initial frame.
            await self._send_frame()

            while True:
                # Note: Try to send at least 1 frame per second, even if the event doesn't get set.
                with contextlib.suppress(TimeoutError):
                    _ = await asyncio.wait_for(self._event.wait(), timeout=1)
                    self._event.clear()

                await self._send_frame()

        except asyncio.CancelledError:
            self._log.debug("cancelled")
            raise

        except ConnectionError:
            self._log.debug("closed by peer")

        finally:
            self._log.info("connection closed")
            self.dispose()

        return resp

    async def _send_frame(self, count=2):
        frame = self._frame

        if not frame or self.response is None:
            return

        frame_num = self._frame_num
        self._log.debug(f"frame {frame_num} @{id(frame):x}+{len(frame)}, marker: {bytes(frame[:4])!r}", icon="🡲")

        # Chrome has a silly bug that sometimes requires the frame to
        # be sent twice lol

        for _ in range(count):
            with MultipartWriter("image/jpeg", boundary=self.boundary) as writer:
                _ = writer.append(memoryview(frame), headers=self.headers)
                await writer.write(self.response, close_boundary=False)

        await self.response.drain()
