# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from asyncio import CancelledError
from pathlib import Path
from subprocess import SubprocessError
from typing import Literal, override

import aiohttp
import blinker

from glimmer.common import logging
from glimmer.common.aio.process import Process
from glimmer.common.result import Err, Ok, Result

from .types import BaseDeviceSettings, CameraError, CameraState, ICamera, SnapshotError


class UStreamerCameraDeviceSettings(BaseDeviceSettings):
    driver: Literal["ustreamer"] = "ustreamer"
    device: str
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

    def to_command_line(self):
        out = [
            f"--device={self.device}",
            "--host=0.0.0.0",
            f"--port={self.port}",
            f"--resolution={self.resolution}",
            f"--format={self.format}",
            f"--desired-fps={self.desired_fps}",
            f"--min-frame-size={self.min_frame_size}",
            f"--quality={self.quality}",
            f"--device-timeout={self.device_timeout}",
            f"--device-error-delay={self.device_error_delay}",
        ]

        if self.persistent:
            out.append("--persistent")

        if self.verbose:
            out.append("--verbose")

        return out


class UStreamerCamera(ICamera):
    def __init__(self, name: str, device_settings: UStreamerCameraDeviceSettings):
        super().__init__()
        self.name = name
        self.device_settings = device_settings
        self.state = CameraState(device=f"ustreamer@{name}")
        self.on_state_changed = blinker.Signal()
        self._log = logging.bind(prefix=f"cameraio:{self.name}")
        self._process = None
        self._run_task = None
        self._session = None

    @override
    async def start(self) -> Result[None, CameraError]:
        self.state.reset()
        _ = self.on_state_changed.send()

        command_options = self.device_settings.to_command_line()

        # TODO: Logfile config
        logfile = Path(f"./ustreamer-{self.name}.log")
        logfile.unlink(missing_ok=True)

        self._process = Process("./ustreamer", command_options, stderr=logfile)

        try:
            await self._process.start()
        except (OSError, ValueError, SubprocessError) as err:
            self._log.error("error while starting ustreamer", err=err)
            self.state.error = str(err)
            return Err(CameraError(f"error while starting ustreamer: {err}"))

        self._run_task = asyncio.create_task(self._run())
        self._run_task.add_done_callback(self._handle_run_settled)

        self._log.success(
            f"streaming {self.device_settings.device} to http://0.0.0.0:{self.device_settings.port} via ustreamer"
        )

        self._session = aiohttp.ClientSession()

        self.state.stream_url = f"http://0.0.0.0:{self.device_settings.port}/stream"
        self.state.snapshot_url = f"http://0.0.0.0:{self.device_settings.port}/snapshot"
        self.state.connected = True
        _ = self.on_state_changed.send()

        return Ok()

    async def _run(self):
        assert self._process is not None

        try:
            result = await self._process.run()

            if result != 0:
                msg = f"ustreamer exited unexpected with code {result}"
                raise RuntimeError(msg)

        except CancelledError:
            pass

        finally:
            self._run_task = None

    def _handle_run_settled(self, fut: asyncio.Future):
        self.state.connected = False

        if fut.cancelled():
            self._log.debug("run() cancelled")

        elif err := fut.exception():
            self._log.error("run() raised exception", err=err)
            self.state.error = str(err)

        else:
            self._log.debug("run() finished", result=fut.result())

        _ = self.on_state_changed.send()

    @override
    async def stop(self) -> Result[None, CameraError]:
        if self._session is not None:
            await self._session.close()
            self._session = None

        self.state.reset()
        _ = self.on_state_changed.send()

        if self._process is not None:
            await self._process.stop()

        return Ok()

    @override
    async def snapshot(self) -> Result[bytes, SnapshotError]:
        if self._session is None or not self.state.snapshot_url:
            return Err(SnapshotError("not connected"))

        async with self._session.get(self.state.snapshot_url) as resp:
            if resp.status != 200:
                return Err(SnapshotError(f"request failed, status code {resp.status}"))

            return Ok(await resp.read())
