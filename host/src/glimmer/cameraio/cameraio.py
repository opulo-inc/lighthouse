# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from typing import Any, Literal

import pydantic

from glimmer.common import logging
from glimmer.common.pydantic import model_validate_default
from glimmer.common.simple_observable_state import SimpleObservableState

from .camera_manager import CameraManager
from .errors import CameraError
from .types import CameraControlValues, CameraDriverConfig, CameraManagerState, CameraSettings, CameraTransforms
from .v4l2 import DeviceInfo, list_devices

CAMERAS = (
    "top",
    "bottom",
    "vision",
)
type CameraName = Literal["top", "bottom", "vision"]
DEFAULT_SETTINGS: dict[CameraName, CameraSettings] = {
    "vision": CameraSettings(driver=CameraDriverConfig(driver="virtual", port=9010)),
    "top": CameraSettings(driver=CameraDriverConfig(driver="null", port=9011)),
    "bottom": CameraSettings(driver=CameraDriverConfig(driver="null", port=9012)),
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

    async def list_devices(self) -> list[DeviceInfo]:
        devices = list_devices()
        self._update_state(devices=devices)
        return devices

    async def set_driver(self, camera: CameraName, driver: CameraDriverConfig):
        mgr = self.camera_mgrs[camera]
        await mgr.set_driver(driver)

    async def set_controls(self, camera: CameraName, controls: CameraControlValues):
        mgr = self.camera_mgrs[camera]
        await mgr.set_controls(controls)

    async def set_transforms(self, camera: CameraName, transforms: CameraTransforms):
        mgr = self.camera_mgrs[camera]
        await mgr.set_transforms(transforms)

    async def set_settings(self, camera: CameraName, settings: CameraSettings):
        mgr = self.camera_mgrs[camera]
        await mgr.set_settings(settings)

    async def get_snapshot(self, camera: CameraName) -> bytes | None:
        mgr = self.camera_mgrs[camera]
        return await mgr.camera.snapshot()

    async def load_settings(self, section: dict[str, Any]):
        if self._lock.locked():
            # Don't try to re-apply settings while we're in the process of applying them.
            return

        async with self._lock:
            self._log.info("loading settings...")

            for camera, mgr in self.camera_mgrs.items():
                settings_dict = section.get(camera)
                settings, err = model_validate_default(CameraSettings, settings_dict, DEFAULT_SETTINGS[camera])
                if err:
                    self._log.warning(f"couldn't load settings for {camera} camera, using defaults", err=err)

                try:
                    await mgr.set_settings(settings)
                except CameraError as err:
                    self._log.exception(f"failed to load settings for {camera}")

    def save_settings(self) -> dict[str, dict[str, Any]]:
        return {camera: mgr.state().settings.model_dump() for camera, mgr in self.camera_mgrs.items()}
