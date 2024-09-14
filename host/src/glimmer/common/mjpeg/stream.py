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

from ._handler import MJPEGStreamHandler
from ._resources import LOG, NO_SIGNAL_JPEG


class MJPEGStream:
    """Manages streaming a single MJPEG feed to multiple clients.

    The HTTP API here is modeled after ustreamer in order to be directly compatible with clients that expect ustreamer,
    so we can easily stub out a real ustreamer camera with a "fake" one driven by Python code.
    """

    def __init__(self, *, log: Logger | None = None):
        super().__init__()
        self.frame_counter = 0
        self.frame = NO_SIGNAL_JPEG
        self._connections: set[MJPEGStreamHandler] = set()
        self._next_id = 0
        self._log = log if log is not None else LOG

    def routes(self) -> list[web.RouteDef]:
        return [
            web.get("/", self.handle_root),
            web.get("/stream", self.handle_stream),
            web.get("/snapshot", self.handle_snapshot),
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
        # Designed to match uStreamer's format, see
        # https://github.com/pikvm/ustreamer/blob/79bbafdc98a65bfac6551505c8d20313dfa0b785/src/ustreamer/http/server.c#L455
        data = {
            "ok": True,
            "result": {
                "instance_id": "",
                "encoder": {"type": "HW", "quality": 0},
                # This might be a lie, but it shouldn't matter for our purposes.
                "source": {
                    "resolution": {"width": 1280, "height": 720},
                    "online": True,
                    "desired_fps": 15,
                    "captured_fps": 15,
                },
                "stream": {"queued_fps": 0, "clients": len(self._connections), "clients_stat": {}},
            },
        }
        return web.json_response(data)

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
