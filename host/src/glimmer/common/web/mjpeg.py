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
from collections.abc import ByteString
from pathlib import Path

from aiohttp import MultipartWriter, web
from loglady import Logger
from multidict import CIMultiDict

from glimmer.common import color, logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.web.runner import WebAppRunner

LOG = logging.bind(prefix="mjpeg")
NO_SIGNAL_JPEG = (Path(__file__).parent / "nosignal.jpg").read_bytes()


def create_mjpeg_streamer(port=9010):
    app = web.Application()
    manager = MJPEGStreamManager()
    _ = app.add_routes(manager.routes())
    runner = WebAppRunner(app, log=LOG, port=port)

    return app, runner, manager


class MultiMJPEGStreams:
    """Manages hosting multiple MJPEG feeds.

    Each feed runs on its own port and its own thread, and the threads are started and stopped together.

    Note: this doesn't support adding new streams after `start()` is called.
    """

    def __init__(self, starting_port=9010):
        super().__init__()
        self._next_port = starting_port
        self._instances: dict[str, tuple[RunnerThread, MJPEGStreamManager]] = {}

    def add(self, name: str, *, port: int | None = None):
        assert name not in self._instances

        if port is None:
            port = self._next_port
            self._next_port += 1

        log = logging.bind(prefix=f"mjpeg:{name}")
        app = web.Application()
        manager = MJPEGStreamManager(log=log)
        _ = app.add_routes(manager.routes())
        runner = WebAppRunner(app, log=log, port=port)
        thread = RunnerThread(runner)

        self._instances[name] = (thread, manager)

    def start(self):
        for thread, _ in self._instances.values():
            thread.start()

    def stop(self):
        for thread, _ in self._instances.values():
            thread.stop()

    def send_frame(self, name: str, frame: ByteString, *, copy: bool = False):
        if copy:
            frame_copy = bytearray()
            frame_copy[:] = frame
            frame = frame_copy

        thread, manager = self._instances[name]

        thread.run_in_loop(manager.send_frame(frame))


class MJPEGStreamManager:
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


class MJPEGStreamHandler:
    """aiohttp web handler that handles relaying MJPEG frames to a single client."""

    headers = CIMultiDict({"Content-Type": "image/jpeg"})

    def __init__(
        self,
        *,
        request: web.Request,
        connection_id: int,
        initial_frame: ByteString | None = None,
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
        self._frame = initial_frame if initial_frame is not None else NO_SIGNAL_JPEG
        self._frame_num = initial_frame_number

        log_color = color.hsvf_to_hex(self.id / 16)
        self._log = log.bind(prefix=f"{log.context.get("prefix", "")} [{log_color}]{self.id}[/]")
        self._log_frames = log_frames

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
        self.response = web.StreamResponse(
            status=200,
            reason="OK",
            headers={"Content-Type": f"multipart/x-mixed-replace;boundary={self.boundary}"},
        )

        _ = await self.response.prepare(req)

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

        return self.response

    async def _send_frame(self, count=2):
        assert self.response is not None

        frame = self._frame

        frame_num = self._frame_num

        if self._log_frames:
            self._log.debug(f"frame {frame_num} @{id(frame):x}+{len(frame)}", icon="🡲")

        # Chrome has a silly bug where it shows the second-to last frame instead of the last frame, which is frankly
        # hilariously cursed. This works around that by just sending the current frame twice.

        for _ in range(count):
            with MultipartWriter("image/jpeg", boundary=self.boundary) as writer:
                _ = writer.append(memoryview(frame), headers=self.headers)
                await writer.write(self.response, close_boundary=False)
            await self.response.drain()
