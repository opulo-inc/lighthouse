# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import concurrent.futures
from asyncio import CancelledError
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, override

from glimmer.cameraio2 import v4l2
from glimmer.cameraio2.driver import BaseDriver
from glimmer.cameraio2.model.errors import StreamingError
from glimmer.common import logging
from glimmer.common.aio.process import Process
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.result import Err, Ok

from . import _http_snapshot


# TODO: This may need to be rolled up into a more general camera config class? Maybe not?
@dataclass(slots=True, kw_only=True, frozen=True)
class Config:
    device: str

    host: str = "0.0.0.0"
    port: int

    resolution: str = "1280x720"
    format: str = "MJPEG"
    desired_fps: int = 15
    min_frame_size: int = 256
    persistent: bool = True
    quality: int = 80
    device_timeout: int = 10
    device_error_delay: int = 1
    verbose: bool = False

    ustreamer_path: Path | str = "ustreamer"
    start_timeout: int = 10
    stop_timeout: int = 5


@dataclass(slots=True, kw_only=True)
class Driver(BaseDriver):
    """A driver that uses `ustreamer` to stream and snapshot from physical cameras and `v4l2` to control them.

    NOTE: If the device does not exist, ustreamer will log and error but will continue to attempt to connect to it. This
          code does not currently attempt to detect this case and raise an error. Same goes for disconnection, ustreamer
          will continue to run and attempt to reconnect.
    """

    name: str
    config: Config

    _process: _UstreamerProcess | None = field(init=False, default=None)

    @property
    def log_path(self) -> Path:
        # TODO: Put this in the correct appdata path
        return Path(f"./{self.name}-ustreamer.log")

    @property
    @override
    def supports_streaming(self) -> bool:
        return True

    @property
    @override
    def supports_controls(self) -> bool:
        return True

    @property
    def base_url(self):
        return f"http://{self.config.host}:{self.config.port}"

    @property
    @override
    def stream_url(self):
        return f"{self.base_url}/stream"

    @override
    def start_stream(self):
        if self._process is not None:
            return Ok(self.stream_url)

        process = _UstreamerProcess(
            name=self.name,
            config=self.config,
            log_path=self.log_path,
        )

        try:
            process.start()
        except StreamingError as err:
            return Err(err)

        self._process = process

        return Ok(self.stream_url)

    @override
    def stop_stream(self):
        if self._process is None:
            return

        process = self._process
        self._process = None

        process.stop()

    @override
    def snapshot(self):
        return _http_snapshot.snapshot(f"{self.base_url}/snapshot")

    @override
    def read_controls(self):
        return v4l2.read_controls(self.config.device)

    @override
    def write_controls(self, controls):
        return v4l2.write_controls(self.config.device, controls)


# TODO: I might make sense to move this into `common` as `BackgroundProcess` or something, since most of the pattern
# here is pretty general.
@dataclass
class _UstreamerProcess:
    name: Final[str]
    config: Final[Config]
    log_path: Path

    log: logging.Logger = field(init=False)
    _thread: RunnerThread = field(init=False)
    _started: concurrent.futures.Future[None] = field(init=False, default_factory=concurrent.futures.Future)

    def __post_init__(self):
        self.log = logging.named(f"ustreamer:{self.name}")
        self._thread = RunnerThread(
            self._async_run,
            name_=f"ustreamer:{self.name}",
        )

    def start(self):
        timeout = self.config.start_timeout

        self.log_path.unlink(missing_ok=True)

        self._thread.start()

        try:
            self._started.result(timeout=timeout)

        except TimeoutError as err:
            msg = f"timed out while waiting for worker thread to start, waited {timeout} seconds"
            self.log.error(msg, err=err)
            raise StreamingError(msg) from err

        except Exception as err:
            self.log.error("unexpected error while starting", err=err)
            msg = f"could not start ustreamer: {err}"
            raise StreamingError(msg) from err

    def stop(self):
        timeout = self.config.stop_timeout

        try:
            self._thread.stop(timeout=timeout)
        except TimeoutError:
            msg = f"timed out while waiting for worker thread to stop, waited {timeout} seconds"
            self.log.warn(msg)

    async def _async_run(self):
        self.log_path.unlink(missing_ok=True)

        self.log.info("starting ustreamer process...")

        process = Process(
            str(self.config.ustreamer_path),
            self._flags,
            stdout=self.log_path,
            stderr=self.log_path,
        )

        try:
            try:
                await process.start()

            except Exception as err:  # noqa: BLE001
                self._started.set_exception(err)
                return

        finally:
            if not self._started.done():
                self._started.set_result(None)

        try:
            result = await process.run()

        # This is the expected exit path, since this should run until cancelled or the main process
        # ends.
        except CancelledError:
            self.log.debug("streaming cancelled and ustreamer process stopped normally")
            raise

        # If it process exits for any other reason, including exiting normally, that's unexpected.
        except Exception as err:  # noqa: BLE001
            self.log.error("unexpected error while running ustreamer", err=err)
            return

        self.log.warning(f"ustreamer process exited unexpectedly with {result!r}")

    @property
    def _flags(self):
        cfg = self.config
        out = [
            f"--device={cfg.device}",
            f"--host={cfg.host}",
            f"--port={cfg.port}",
            f"--resolution={cfg.resolution}",
            f"--format={cfg.format}",
            f"--desired-fps={cfg.desired_fps}",
            f"--min-frame-size={cfg.min_frame_size}",
            f"--quality={cfg.quality}",
            f"--device-timeout={cfg.device_timeout}",
            f"--device-error-delay={cfg.device_error_delay}",
        ]

        if cfg.persistent:
            out.append("--persistent")

        if cfg.verbose:
            out.append("--verbose")

        return out
