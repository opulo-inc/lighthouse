# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path
from subprocess import SubprocessError
from typing import override

import aiohttp

from glimmer.common.aio.process import Process

from . import v4l2
from ._base_camera import BaseCamera
from .errors import CameraError, ControlReadError, ControlWriteError, NoDeviceControlError, NoDeviceSnapshotError
from .http_camera import HTTPRequestSnapshotError
from .types import CameraControls, CameraControlValues, CameraDriverConfig, CameraSettings
from .v4l2.types import V4L2Error


class UstreamerCamera(BaseCamera):
    def __init__(self, name: str, settings: CameraSettings):
        super().__init__(name, settings)
        self._process = None
        self._session = None

        # TODO: Logfile config
        self._ustreamer_log_file = Path(f"./{self.name}-ustreamer.log")

    @override
    async def run(self):
        try:
            await self._start()

            assert self._process is not None
            result = await self._process.run()

            raise UnexpectedExitError(result, self._ustreamer_log_file)  # noqa: TRY301

        except Exception as err:  # noqa: BLE001
            self.update_state(error=str(err))

        finally:
            self.update_state(connected=False)

            if self._session is not None:
                await self._session.close()
                self._session = None

            self._process = None

    async def _start(self):
        self.reset_state()
        driver = self.settings.driver

        command_options = _driver_config_to_command_line(driver)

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
            self.log.error("error while starting ustreamer", err=err)
            raise StartupError() from err

        self._session = aiohttp.ClientSession()

        self.update_state(
            connected=True,
            stream_url=f"http://0.0.0.0:{driver.port}/stream",
            snapshot_url=f"http://0.0.0.0:{driver.port}/snapshot",
        )

        self.log.success(f"streaming {driver.device} to http://0.0.0.0:{driver.port} via ustreamer")

        # Attempt to write controls after startup
        try:
            await self.set_controls(self.settings.controls, force_all=True)
            self.log.success("wrote and read-back controls")
        except CameraError as err:
            self.log.warning("couldn't write controls", err=err)

    @override
    async def snapshot(self) -> bytes:
        ss_url = self.state().snapshot_url

        if self._session is None or not ss_url:
            raise NoDeviceSnapshotError()

        async with self._session.get(ss_url) as resp:
            if resp.status != 200:
                raise HTTPRequestSnapshotError(resp.status)

            snapshot = await resp.read()

        return super().apply_image_transforms(snapshot)

    @override
    async def get_controls(self) -> CameraControls:
        driver = self.settings.driver
        if driver.device is None:
            raise NoDeviceControlError()

        try:
            controls = v4l2.read_device_controls(driver.device)
        except V4L2Error as err:
            raise ControlReadError() from err

        self.update_state(controls=controls)
        return controls

    @override
    async def set_controls(self, values: CameraControlValues, force_all=False) -> CameraControls:
        driver = self.settings.driver
        if driver.device is None:
            raise NoDeviceControlError()

        state = self.state()
        if not force_all and state.controls is not None:
            current_values = CameraControlValues.from_controls(state.controls)
            values = current_values.changed_only(values)

        try:
            controls = v4l2.write_device_controls(driver.device, values)
        except V4L2Error as err:
            raise ControlWriteError() from err

        self.update_state(controls=controls)
        return controls


class UnexpectedExitError(CameraError):
    def __init__(self, code, logfile):
        super().__init__(f"Ustreamer process exited unexpectedly with code {code}, see {logfile}")


class StartupError(CameraError):
    def __init__(self):
        super().__init__("Error while starting ustreamer")


def _driver_config_to_command_line(driver: CameraDriverConfig) -> list[str]:
    out = [
        f"--device={driver.device}",
        "--host=0.0.0.0",
        f"--port={driver.port}",
        f"--resolution={driver.resolution}",
        f"--format={driver.format}",
        f"--desired-fps={driver.desired_fps}",
        f"--min-frame-size={driver.min_frame_size}",
        f"--quality={driver.quality}",
        f"--device-timeout={driver.device_timeout}",
        f"--device-error-delay={driver.device_error_delay}",
    ]

    if driver.persistent:
        out.append("--persistent")

    if driver.verbose:
        out.append("--verbose")

    return out
