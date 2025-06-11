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

from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.web.runner import WebAppRunner

from ._resources import LOG
from .stream import MJPEGStream


class MJPEGMultiStream:
    """Manages serving multiple MJPEG feeds.

    Each feed runs on its own port and its own thread, and the threads are started and stopped together.

    Note: this doesn't support adding new streams after `start()` is called.
    """

    def __init__(self, starting_port=9010):
        super().__init__()
        self._next_port = starting_port
        self._instances: dict[str, tuple[RunnerThread, WebAppRunner, MJPEGStream]] = {}

    def add(self, name: str, *, port: int | None = None):
        assert name not in self._instances

        if port is None:
            port = self._next_port
            self._next_port += 1

        log = LOG.bind(prefix=f"mjpeg:{name}")
        app = web.Application()
        manager = MJPEGStream(log=log)
        _ = app.add_routes(manager.routes())
        runner = WebAppRunner(app, log=log, port=port)
        thread = RunnerThread(runner)

        self._instances[name] = (thread, runner, manager)

    def start(self):
        for thread, _, _ in self._instances.values():
            thread.start()

    def stop(self):
        for thread, _, _ in self._instances.values():
            thread.stop()

    def send_frame(self, name: str, frame: ByteString, *, copy: bool = False):
        if copy:
            frame_copy = bytearray()
            frame_copy[:] = frame
            frame = frame_copy

        thread, _, manager = self._instances[name]

        thread.run_in_loop(manager.send_frame(frame))

    def url(self, name: str) -> str:
        _, runner, _ = self._instances[name]
        return f"http://{runner.host}:{runner.port}"
