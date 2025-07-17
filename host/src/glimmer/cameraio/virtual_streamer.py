# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Buffer
from typing import override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.events import Emitter
from glimmer.common.web.runner import WebAppRunner

from .errors import StreamingError
from .mjpeg import MJPEGStream
from .types import (
    CameraConfig,
    ICameraStreamer,
)


class VirtualStreamer(ICameraStreamer):
    """Provides a "virtual" camera stream, useful for testing and for sending generated images to the client.

    It runs a webserver in a separate thread that emulates ustreamer's HTTP interface. New frames can be sent
    to the client via `send_frame()`.
    """

    def __init__(self, name: str, config: CameraConfig):
        super().__init__()
        self.name = name
        self.config = config
        self.on_stream_stopped, self._on_stream_stopped = Emitter[Exception | None].pair()
        self._log = logging.bind(prefix=f"camera:{name}:virtual")

        if self.config.port is None:
            msg = "port must specified"
            raise ValueError(msg)

        self._manager = MJPEGStream(log=self._log)

        app = web.Application()
        _ = app.add_routes(self._manager.routes())
        runner = WebAppRunner(app, log=self._log, port=self.config.port)

        self._thread: RunnerThread = RunnerThread(runner, name_=f"cameraio:{self.name}")
        self._thread.promise.add_settled_callback(lambda promise: self._on_stream_stopped(promise.error))

    @override
    def is_streaming(self):
        return self._thread.is_alive

    @override
    def stream_url(self):
        return f"http://0.0.0.0:{self.config.port}/stream"

    @override
    def snapshot_url(self):
        return f"http://0.0.0.0:{self.config.port}/snapshot"

    @override
    def start(self) -> None:
        try:
            self._thread.start()
        except Exception as err:
            self._log.error("error starting virtual stream", err=err)
            raise StreamingError() from err

        self._log.success(f"streaming to http://0.0.0.0:{self.config.port}")

    @override
    def stop(self) -> None:
        if not self._thread.is_alive:
            return
        self._thread.stop()

    @override
    def error(self) -> Exception | None:
        return self._thread.promise.error

    def send_frame(self, frame: Buffer):
        if not self._thread or not self._thread.is_alive:
            # TODO: We shouldn't error here, but maybe log?
            return

        self._thread.run_in_loop(self._manager.send_frame(frame))
