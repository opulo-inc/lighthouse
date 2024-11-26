# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from typing import Any, Literal

import pydantic

from glimmer.common import canvas2d, logging
from glimmer.common.events import Emitter
from glimmer.common.pydantic import model_validate_default
from glimmer.common.simple_observable_state import SimpleObservableState

from .camera_manager import CameraManager
from .types import CameraManagerState, CameraSettings, ControlValues
from .v4l2 import DeviceInfo, list_devices
from .virtual_camera import VirtualCamera

CAMERAS = (
    "top",
    "bottom",
    "vision",
)
type CameraName = Literal["top", "bottom", "vision"]
DEFAULT_SETTINGS: dict[CameraName, CameraSettings] = {
    "vision": CameraSettings(driver="virtual", port=9010),
    "top": CameraSettings(driver="null"),
    "bottom": CameraSettings(driver="null"),
}


class CameraIOState(pydantic.BaseModel):
    top: CameraManagerState = pydantic.Field(default_factory=CameraManagerState)
    bottom: CameraManagerState = pydantic.Field(default_factory=CameraManagerState)
    vision: CameraManagerState = pydantic.Field(default_factory=CameraManagerState)

    devices: list[DeviceInfo] = pydantic.Field(default_factory=list)


class CameraIO:
    def __init__(self):
        super().__init__()
        self._log = logging.bind(prefix="cameraio")

        self._lock = asyncio.Lock()

        self.state, _, self._update_state, self.on_state_changed = SimpleObservableState.create(CameraIOState())
        self.on_settings_changed, self._on_settings_changed = Emitter.pair()
        self.on_controls_changed, self._on_controls_changed = Emitter.pair()

        self.camera_mgrs: dict[CameraName, CameraManager] = {
            "vision": CameraManager(name="vision"),
            "top": CameraManager(name="top"),
            "bottom": CameraManager(name="bottom"),
        }

        for mgr in self.camera_mgrs.values():
            mgr.on_state_changed(lambda _: self.update_state())

    def update_state(self):
        self._update_state(
            top=self.camera_mgrs["top"].state(),
            bottom=self.camera_mgrs["bottom"].state(),
            vision=self.camera_mgrs["vision"].state(),
        )

    async def run(self):
        async with asyncio.TaskGroup() as tg:
            devices = await self.list_devices()
            self._log.info("camera devices found:")
            for device in devices:
                self._log.info(f"- {device.path}: {device.name}")

            for mgr in self.camera_mgrs.values():
                tg.create_task(mgr())

            tg.create_task(self._debug_task())

    async def list_devices(self) -> list[DeviceInfo]:
        devices = list_devices()
        self._update_state(devices=devices)
        return devices

    async def apply_settings(
        self, camera: CameraName, settings: CameraSettings | dict | None, *, use_default: bool = False
    ) -> CameraSettings:
        settings_, err = model_validate_default(CameraSettings, settings, DEFAULT_SETTINGS[camera])
        if err:
            if use_default:
                self._log.warning(f"couldn't load settings for {camera} camera, using defaults", err=err)
            else:
                raise err

        mgr = self.camera_mgrs[camera]

        if not settings_.controls:
            settings_.controls = mgr.state().settings.controls

        await mgr.handle_settings_changed(settings_)
        self._on_settings_changed()

        self._log.info(f"applied settings for {camera} camera")

        return settings_

    async def apply_settings_combined(self, section: dict[str, Any]):
        # TODO: I don't love the name of this method. It's used to load from the full settings file,
        # see cameraio_worker.py.
        async with self._lock:
            self._log.info("loading settings for all cameras...")
            for camera in CAMERAS:
                settings = section.get(camera)
                await self.apply_settings(camera, settings, use_default=True)

    def get_settings_combined(self) -> dict[str, dict[str, Any]]:
        return {name: mgr.state().settings.model_dump() for name, mgr in self.camera_mgrs.items()}

    async def write_controls(self, camera: CameraName, values: ControlValues):
        mgr = self.camera_mgrs[camera]
        await mgr.write_controls(values)
        self._on_controls_changed()

    async def get_snapshot(self, camera: CameraName) -> bytes | None:
        mgr = self.camera_mgrs[camera]
        return await mgr.camera.snapshot()

    async def _debug_task(self):
        # TODO: This is debug code to help with testing out this subsystem

        # last_state = None
        frames = [_generate_frame(f"{n}") for n in range(1, 10)]
        frame_idx = 0

        mgr = self.camera_mgrs["vision"]

        while True:
            await asyncio.sleep(1)

            # if last_state != self.state:
            #     last_state = self.state.model_copy()
            #     log.info("cameraio state", state=last_state)

            if not isinstance(mgr.camera, VirtualCamera):
                continue

            frame = frames[frame_idx % len(frames)]
            await mgr.camera.send_frame(frame)
            frame_idx += 1


def _generate_frame(text: str):
    canvas = canvas2d.Canvas(640, 480)
    ctx = canvas.get_context()
    ctx.fill_style = (0, 1, 1, 1)
    ctx.fill_rect(0, 0, 640, 480)
    ctx.fill_style = (0, 0, 0, 1)
    ctx.fill_text(text, 100, 240)
    return canvas.to_image().encode("jpg")
