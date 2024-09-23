# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path
from subprocess import SubprocessError
from typing import Literal, override

import aiohttp

from glimmer.common import logging
from glimmer.common.aio.process import Process
from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.subsystems.cameraio import _v4l2

from ._base_camera import BaseCamera
from .types import BaseDeviceSettings, CameraError, CameraState, ControlError, Controls, ControlValues, SnapshotError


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


class UStreamerCamera(BaseCamera):
    def __init__(self, name: str, device_settings: UStreamerCameraDeviceSettings):
        super().__init__()
        self.name = name
        self.device_settings: UStreamerCameraDeviceSettings = device_settings
        self.state = CameraState(device=f"{name}:ustreamer")
        self._log = logging.bind(prefix=f"cameraio:{self.name}")
        self._process = None
        self._session = None

        # TODO: Logfile config
        self._ustreamer_log_file = Path(f"./{self.name}-ustreamer.log")

    @override
    async def run(self) -> Result[None, CameraError]:
        result = await self._start()

        if is_err(result):
            return result

        try:
            assert self._process is not None
            result = await self._process.run()

            err = CameraError(
                f"ustreamer process exited unexpectedly with code {result}, see {self._ustreamer_log_file}"
            )
            self.update_state(error=str(err))
            return Err(err)

        finally:
            self.update_state(connected=False)

            if self._session is not None:
                await self._session.close()
                self._session = None

            self._process = None

        return Ok()

    async def _start(self) -> Result[None, CameraError]:
        self.reset_state()

        command_options = self.device_settings.to_command_line()

        self._ustreamer_log_file.unlink(missing_ok=True)

        self._process = Process(
            # TODO: make ustreamer path configurable?
            "ustreamer",
            command_options,
            stdout=self._ustreamer_log_file,
            stderr=self._ustreamer_log_file,
        )

        try:
            await self._process.start()
        except (OSError, ValueError, SubprocessError) as err:
            self._log.error("error while starting ustreamer", err=err)
            self.update_state(error=str(err))

            return Err(CameraError(f"error while starting ustreamer: {err}"))

        self._session = aiohttp.ClientSession()

        self.update_state(
            connected=True,
            stream_url=f"http://0.0.0.0:{self.device_settings.port}/stream",
            snapshot_url=f"http://0.0.0.0:{self.device_settings.port}/snapshot",
        )

        self._log.success(
            f"streaming {self.device_settings.device} to http://0.0.0.0:{self.device_settings.port} via ustreamer"
        )

        result = await self.read_controls()
        if is_err(result):
            self._log.warning("unable to read device controls", err=result.unwrap_err())
        else:
            self._log.debug("device controls loaded")

        return Ok()

    @override
    async def snapshot(self) -> Result[bytes, SnapshotError]:
        if self._session is None or not self.state.snapshot_url:
            return Err(SnapshotError("not connected"))

        async with self._session.get(self.state.snapshot_url) as resp:
            if resp.status != 200:
                return Err(SnapshotError(f"request failed, status code {resp.status}"))

            return Ok(await resp.read())

    @override
    async def read_controls(self) -> Result[Controls, CameraError]:
        result = _v4l2.read_device_controls(self.device_settings.device)

        if is_err(result):
            return Err(ControlError.wrap("unable to read controls", result.unwrap_err()))

        controls = result.unwrap()
        self.update_state(controls=controls)
        return Ok(controls)

    @override
    async def write_controls(self, values: ControlValues) -> Result[Controls, CameraError]:
        result = _v4l2.write_device_controls(self.device_settings.device, values)

        if is_err(result):
            return Err(ControlError.wrap("unable to write controls", result.unwrap_err()))

        controls = result.unwrap()
        self.update_state(controls=controls)
        return Ok(controls)
