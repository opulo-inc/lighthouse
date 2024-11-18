# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path
from subprocess import SubprocessError
from typing import Literal, override

import aiohttp
import cv2
import numpy as np

from glimmer.cameraio.v4l2.types import V4L2Error
from glimmer.common.aio.process import Process

from . import v4l2
from ._base_camera import BaseCamera
from .types import CameraError, CameraSettings, ControlError, Controls, ControlValues, SnapshotError


class UstreamerCamera(BaseCamera):
    def __init__(self, name: str, settings: CameraSettings):
        super().__init__(name, settings, device=f"ustreamer:{settings.device}")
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

            err = CameraError(
                f"ustreamer process exited unexpectedly with code {result}, see {self._ustreamer_log_file}"
            )
            self.update_state(error=str(err))
            raise err

        finally:
            self.update_state(connected=False)

            if self._session is not None:
                await self._session.close()
                self._session = None

            self._process = None

    async def _start(self):
        self.reset_state()

        command_options = _settings_to_command_line(self.settings)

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
            wrapped_err = CameraError.wrap("error while starting ustreamer", err)
            self.update_state(error=str(err))
            raise wrapped_err from err

        self._session = aiohttp.ClientSession()

        self.update_state(
            connected=True,
            stream_url=f"http://0.0.0.0:{self.settings.port}/stream",
            snapshot_url=f"http://0.0.0.0:{self.settings.port}/snapshot",
        )

        self.log.success(f"streaming {self.settings.device} to http://0.0.0.0:{self.settings.port} via ustreamer")

        # Attempt to write controls after startup
        try:
            await self.write_controls(self.settings.controls, force_all=True)
            self.log.success("wrote and read-back controls")
        except CameraError as err:
            self.log.warning("couldn't write controls", err=err)

    @override
    async def snapshot(self) -> bytes:
        if self._session is None or not self.state.snapshot_url:
            msg = "not connected"
            raise SnapshotError(msg)

        async with self._session.get(self.state.snapshot_url) as resp:
            if resp.status != 200:
                msg = f"request failed, status code {resp.status}"
                raise SnapshotError(msg)

            snapshot = await resp.read()

            # HACK: Because basically no cameras support hardware flip/rotation, we apply the flip and rotation manually
            # here before handing the snapshot off. See the note in CameraSettings.
            snapshot = _apply_rotation_and_flip(
                snapshot,
                hflip=self.settings.flip_horizontal,
                vflip=self.settings.flip_vertical,
                rotation=self.settings.rotation,
            )

            return snapshot

    @override
    async def read_controls(self) -> Controls:
        if self.settings.device is None:
            msg = "settings.device not set"
            raise ControlError(msg)

        try:
            controls = v4l2.read_device_controls(self.settings.device)
        except V4L2Error as err:
            msg = "unable to read controls"
            raise ControlError.wrap(msg, err) from err

        self.update_state(controls=controls)
        return controls

    @override
    async def write_controls(self, values: ControlValues, force_all=False) -> Controls:
        if self.settings.device is None:
            msg = "settings.device not set"
            raise ControlError(msg)

        if not force_all and self.state.controls is not None:
            current_values = ControlValues.from_controls(self.state.controls)
            values = current_values.changed_only(values)

        try:
            controls = v4l2.write_device_controls(self.settings.device, values)
        except V4L2Error as err:
            msg = "unable to write controls"
            raise ControlError.wrap(msg, err) from err

        self.update_state(controls=controls)
        return controls


def _settings_to_command_line(settings: CameraSettings) -> list[str]:
    out = [
        f"--device={settings.device}",
        "--host=0.0.0.0",
        f"--port={settings.port}",
        f"--resolution={settings.resolution}",
        f"--format={settings.format}",
        f"--desired-fps={settings.desired_fps}",
        f"--min-frame-size={settings.min_frame_size}",
        f"--quality={settings.quality}",
        f"--device-timeout={settings.device_timeout}",
        f"--device-error-delay={settings.device_error_delay}",
    ]

    if settings.persistent:
        out.append("--persistent")

    if settings.verbose:
        out.append("--verbose")

    return out


def _apply_rotation_and_flip(
    src: bytes, *, hflip: bool = False, vflip: bool = False, rotation: Literal[0, 90, 180, 270] = 0
) -> bytes:
    if not hflip and not vflip and rotation == 0:
        return src

    src_array = np.frombuffer(src, np.uint8)
    img = cv2.imdecode(src_array, cv2.IMREAD_UNCHANGED)

    if hflip and vflip:
        cv2.flip(img, -1, img)
    elif hflip:
        cv2.flip(img, 1, img)
    elif vflip:
        cv2.flip(img, 0, img)

    match rotation:
        case 0:
            pass
        case 90:
            img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        case 180:
            cv2.rotate(img, cv2.ROTATE_180, img)
        case 270:
            img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)

    _, dst = cv2.imencode(".jpg", img)
    return dst.tobytes()
