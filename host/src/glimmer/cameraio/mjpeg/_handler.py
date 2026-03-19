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
from collections.abc import Buffer

from aiohttp import MultipartWriter, web
from loglady import Logger
from multidict import CIMultiDict

from glimmer.common import colormaps

from ._resources import NO_SIGNAL_JPEG


class MJPEGStreamHandler:
    """aiohttp web handler that handles relaying MJPEG frames to a single client."""

    headers = CIMultiDict({"Content-Type": "image/jpeg"})

    def __init__(
        self,
        *,
        request: web.Request,
        connection_id: int,
        initial_frame: Buffer | None = None,
        initial_frame_number: int = 0,
        log: Logger,
        log_frames: bool = False,
    ):
        super().__init__()
        self.id = connection_id
        self.request: web.Request = request
        self.boundary = f"boundary-{uuid.uuid4().hex}"
        self.response = None

        self._event = asyncio.Event()
        self._frame: Buffer | None = initial_frame if initial_frame is not None else NO_SIGNAL_JPEG
        self._frame_num = initial_frame_number

        log_color = colormaps.wheel(self.id, step=15)

        def prefixer(record):
            record.message = f"[{log_color}]{self.id}[/] ● {record.message}"

        self._log = log.attach(prefixer)

        self._log_frames = log_frames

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
        self.response = web.StreamResponse(
            status=200,
            reason="OK",
            headers={"Content-Type": f"multipart/x-mixed-replace;boundary={self.boundary}"},
        )

        _ = await self.response.prepare(req)

        self._log.info(f"streaming to {self.peer} started")
        exit_reason = None

        try:
            # Send initial frame.
            await self._send_frame()

            while True:
                # Note: Try to send at least 1 frame per second, even if the event doesn't get set.
                with contextlib.suppress(TimeoutError):
                    _ = await asyncio.wait_for(self._event.wait(), timeout=1)
                    self._event.clear()

                await self._send_frame()

        except (asyncio.CancelledError, web.GracefulExit):
            exit_reason = "cancelled"
            raise

        except ConnectionError:
            exit_reason = "closed by peer"

        finally:
            self._log.info(f"connection closed ({exit_reason})")

        return self.response

    async def _send_frame(self, count=2):
        assert self.response is not None

        frame = self._frame
        frame_num = self._frame_num

        if frame is None:
            return

        frameview = memoryview(frame)

        if self._log_frames:
            self._log.debug(f"frame {frame_num} @{id(frame):x}+{len(frameview)}", icon="🡲")

        # Chrome has a silly bug where it shows the second-to last frame instead of the last frame, which is frankly
        # hilariously cursed. This works around that by just sending the current frame twice.

        for _ in range(count):
            with MultipartWriter("image/jpeg", boundary=self.boundary) as writer:
                _ = writer.append(frameview, headers=self.headers)
                await writer.write(self.response, close_boundary=False)  # pyright: ignore[reportArgumentType] - web.StreamResponse is actually acceptable here, type hint is just wrong.
            await self.response.drain()
