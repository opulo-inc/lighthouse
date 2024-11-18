# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Basic Python-based MJPEG streamer used primarily to send host-generated images to the client.

This implementation isn't intended for high-framerate/high-throughput streaming, as doing all this in Python is
comparatively slow. The actual cameras are streamed using ustreamer.
"""

from __future__ import annotations

from collections.abc import ByteString

from aiohttp import web
from loglady import Logger

from . import _ustreamer_compat
from ._handler import MJPEGStreamHandler
from ._resources import LOG, NO_SIGNAL_JPEG


class MJPEGStream:
    """Manages streaming a single MJPEG feed to multiple clients.

    The HTTP API here is modeled after ustreamer in order to be directly compatible with clients that expect ustreamer,
    so we can easily stub out a real ustreamer camera with a "fake" one driven by Python code.

    From within Python code, `send_frame()` can be use to update the image sent to clients.

    For testing purposes, an image can be sent to `/send` via HTTP POST which will internally call `send_frame()`. See
    `__main__.py` for more details.
    """

    def __init__(self, *, log: Logger | None = None):
        super().__init__()
        self.frame_counter = 0
        self.frame = NO_SIGNAL_JPEG
        self.state_response = _ustreamer_compat.StateResponse()
        self._connections: set[MJPEGStreamHandler] = set()
        self._next_id = 0
        self._log = log if log is not None else LOG

    def routes(self) -> list[web.RouteDef]:
        return [
            web.get("/", self.handle_root),
            web.get("/stream", self.handle_stream),
            web.get("/snapshot", self.handle_snapshot),
            web.get("/state", self.handle_state),
            web.post("/send", self.handle_send),
        ]

    async def send_frame(self, frame: ByteString | None) -> None:
        """Sends a new frame to all connections.

        Frame is expected to be a `bytes` or `memoryview` containing an encoded JPEG.

        Note: this must be called within the asyncio event loop, and the frame's data must stay valid until the next
        call to send_frame(). Be careful with native object wrappers that can act as references to data that might be
        freed even if the Python wrapper still has references.
        """
        if frame is None:
            frame = NO_SIGNAL_JPEG

        self.frame = memoryview(frame)
        self.frame_counter += 1

        for conn in self._connections:
            conn.notify(frame, self.frame_counter)

    async def handle_send(self, req: web.Request):
        if req.content_type != "image/jpeg":
            return web.Response(body="must be image/jpeg", status=400)

        frame = await req.read()

        self._log.info(f"frame updated via /send {len(frame)} bytes")

        await self.send_frame(frame)

        return web.Response(body="ok")

    async def handle_root(self, req: web.Request):
        return web.Response(
            text="""
            <!doctype html>
            <html>
                <body>
                    <ul>
                        <li><a href="/stream">view live stream</a></li>
                        <li><a href="/snapshot">get snapshot</a></li>
                        <li><a href="/state">get state</a></li>
                    </ul>
                </body>
            </html>
        """,
            content_type="text/html",
        )

    async def handle_state(self, req: web.Request):
        self.state_response.result.stream.clients = len(self._connections)
        return web.json_response(text=self.state_response.model_dump_json(indent=2))

    async def handle_snapshot(self, req: web.Request):
        return web.Response(body=self.frame, status=200, content_type="image/jpeg")

    async def handle_stream(self, req: web.Request):
        self._next_id += 1

        handler = MJPEGStreamHandler(
            request=req,
            connection_id=self._next_id,
            initial_frame=self.frame,
            initial_frame_number=self.frame_counter,
            log=self._log,
        )
        self._connections.add(handler)

        try:
            return await handler(req)
        finally:
            self._connections.remove(handler)
