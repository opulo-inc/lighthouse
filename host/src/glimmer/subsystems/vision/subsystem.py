# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import contextlib
import functools
import time
import uuid
from pathlib import Path

from aiohttp import MultipartWriter, web
from multidict import CIMultiDict

from glimmer.common import color, logging
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.common.threading.looping import LoopingThread
from glimmer.common.web.runner import WebAppRunner

log = logging.bind(prefix="vision")


def setup_subsystem(context: IAsyncIOServiceContext):
    service = _VisionService()

    context.async_run = service.run
    context.async_start = service.start
    context.async_stop = service.stop

    last_frame = 0

    def test_sender():
        nonlocal last_frame
        last_frame += 1
        frame_num = (last_frame % 3) + 1
        data = Path(f"./{frame_num}.jpg").read_bytes()

        _ = context.call_soon(service.send_frame(data))

        time.sleep(0.2)

    sender_thread = LoopingThread(test_sender)
    sender_thread.start()

    context.listen("on_stop", lambda: sender_thread.stop())


class _VisionService:
    def __init__(self):
        super().__init__()
        self._app = web.Application()
        self._mjpeg_stream_manager = _MJPEGStreamManager()

        _ = self._app.add_routes(
            [
                web.get("/stream", self._mjpeg_stream_manager.handle_request),
            ]
        )
        self._runner = WebAppRunner(self._app, log=log, port=8090)

    async def run(self):
        await self._runner()

    async def start(self):
        _ = await self._runner.ready.wait()

    async def stop(self):
        pass

    async def send_frame(self, frame):
        self._mjpeg_stream_manager.send_frame(frame)


class _MJPEGStreamManager:
    """manages streaming a single MJPEG feed to multiple clients."""

    def __init__(self):
        super().__init__()
        self.frame_counter = 0
        self.frame = None
        self._connections: set[_MJPEGStreamHandler] = set()
        self._next_id = 0

    def send_frame(self, frame):
        self.frame = frame
        self.frame_counter += 1

        for conn in self._connections:
            conn.notify(frame, self.frame_counter)

    async def handle_request(self, req: web.Request):
        self._next_id += 1

        handler = _MJPEGStreamHandler(connection_id=self._next_id, request=req)
        self._connections.add(handler)

        try:
            return await handler(req)
        finally:
            self._connections.remove(handler)


class _MJPEGStreamHandler:
    """aiohttp web handler that handles relaying MJPEG frames to a single client."""

    headers = CIMultiDict({"Content-Type": "image/jpeg"})

    def __init__(self, connection_id: int, request: web.Request):
        super().__init__()
        self.id = connection_id
        self.request: web.Request = request
        self.boundary = f"boundary-{uuid.uuid4().hex}"
        self.response = None

        self._event = asyncio.Event()
        self._frame = None
        self._frame_num = None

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
            with MultipartWriter("image/jpeg", boundary=self.boundary) as writer:
                # Send initial frame.
                await self._send_frame(writer)

                while True:
                    # TODO: Try to send at least 1 frame per second, even if the event doesn't get set.
                    with contextlib.suppress(TimeoutError):
                        _ = await asyncio.wait_for(self._event.wait(), timeout=5)
                        self._event.clear()

                    await self._send_frame(writer)

        except asyncio.CancelledError:
            self._log.debug("cancelled")
            raise

        except ConnectionError:
            self._log.debug("closed by peer")

        finally:
            self._log.info("connection closed")
            self.dispose()

        return resp

    async def _send_frame(self, writer, count=2):
        frame = self._frame

        if not frame:
            return

        # frame_num = self._frame_num
        # self._log.debug(f"frame {frame_num} @ {id(frame):x}", icon="🡲")

        # Chrome has a silly bug that sometimes requires the frame to
        # be sent twice lol
        for _ in range(count):
            writer.append(frame, headers=self.headers)
            await writer.write(self.response, close_boundary=False)
