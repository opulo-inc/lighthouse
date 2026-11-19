# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path
from subprocess import SubprocessError
from typing import override

from glimmer.common import logging
from glimmer.common.aio.process import Process
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.events import Emitter
from glimmer.common.threading.promise import Promise

from .errors import StreamingError
from .types import CameraConfig, CapturedException, ICameraStreamer

_USTREAMER_PATH = "ustreamer"


class UstreamerStreamer(ICameraStreamer):
    """Provides a stream backed by `ustreamer`, a lightweight MJPEG video capture and streaming program."""

    def __init__(self, name: str, port: int, config: CameraConfig):
        super().__init__()
        self.name = name
        self.port = port
        self.config = config
        self.on_stream_stopped = Emitter[CapturedException | None]()
        self._log = logging.named(f"camera:{name}:ustreamer")

        self._log_file = Path(f"./{self.name}-ustreamer.log")

        self._started = Promise()
        self._thread = RunnerThread(self._run_process)
        self._thread.promise.add_settled_callback(
            lambda promise: self.on_stream_stopped.emit(CapturedException.create(promise.error))
        )
        self._flags = _config_to_ustreamer_flags(self.port, self.config)
        self._process = Process(
            _USTREAMER_PATH,
            self._flags,
            stdout=self._log_file,
            stderr=self._log_file,
        )

    async def _run_process(self):
        self._log_file.unlink(missing_ok=True)

        try:
            await self._process.start()
        except (OSError, ValueError, SubprocessError) as err:
            self._log.error("error while starting ustreamer", err=err)
            msg = "could not start ustreamer"
            stream_err = StreamingError(msg)
            self._started.reject(stream_err)
            raise stream_err from err

        self._started.resolve(None)
        result = await self._process.run()

        raise UnexpectedStreamExitError(result, self._log_file)

    @override
    def is_streaming(self):
        return self._process.running

    @override
    def stream_url(self):
        return f"http://0.0.0.0:{self.port}/stream"

    @override
    def snapshot_url(self):
        return f"http://0.0.0.0:{self.port}/snapshot"

    @override
    def start(self) -> None:
        try:
            self._thread.start()
            self._log.success(f"streaming {self.config.device} to http://0.0.0.0:{self.port}")

            return self._started.result()

        except Exception as err:
            self._log.error(f"error starting ustreamer for {self.config.device}", err=err)
            raise StreamingError() from err

    @override
    def stop(self) -> None:
        if not self._thread.is_alive:
            return
        self._thread.stop()

    @override
    def error(self):
        return CapturedException.create(self._thread.promise.error)


class UnexpectedStreamExitError(StreamingError):
    def __init__(self, code, logfile):
        super().__init__(f"ustreamer exited unexpectedly with code {code}, see {logfile}")


def _config_to_ustreamer_flags(port: int, config: CameraConfig) -> list[str]:
    out = [
        f"--device={config.device}",
        "--host=0.0.0.0",
        f"--port={port}",
        f"--resolution={config.resolution}",
        f"--format={config.format}",
        f"--desired-fps={config.desired_fps}",
        f"--min-frame-size={config.min_frame_size}",
        f"--device-timeout={config.device_timeout}",
        f"--device-error-delay={config.device_error_delay}",
        "--tcp-nodelay",
    ]

    if config.format == "MJPEG":
        out.append("--encoder=hw")

    if config.persistent:
        out.append("--persistent")

    if config.verbose:
        out.append("--verbose")

    return out
