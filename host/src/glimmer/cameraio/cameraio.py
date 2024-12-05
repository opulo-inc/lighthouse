# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, Protocol, override

import pydantic

from glimmer import settings
from glimmer.cameraio.types import CameraControls
from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.pydantic import model_validate_default
from glimmer.common.simple_observable_state import SimpleObservableState

from .errors import CameraError, SnapshotError
from .managed_camera import ManagedCamera
from .types import CameraConfig, CameraControlValues, CameraSettings, CameraState, CameraTransforms
from .v4l2 import DeviceInfo, list_devices

type CameraName = Literal["top", "bottom", "vision"]
CAMERAS: Sequence[CameraName] = (
    "top",
    "bottom",
    "vision",
)
DEFAULT_SETTINGS: dict[CameraName, CameraSettings] = {
    "vision": CameraSettings(config=CameraConfig(type="virtual", port=9010)),
    "top": CameraSettings(config=CameraConfig(type="null", port=9011)),
    "bottom": CameraSettings(config=CameraConfig(type="null", port=9012)),
}


class CameraIOState(pydantic.BaseModel):
    top: CameraState = pydantic.Field(default_factory=CameraState)
    bottom: CameraState = pydantic.Field(default_factory=CameraState)
    vision: CameraState = pydantic.Field(default_factory=CameraState)
    devices: list[DeviceInfo] = pydantic.Field(default_factory=list)


class ICameraIO(Protocol):
    def state(self) -> CameraIOState: ...
    def set_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls: ...
    def take_snapshot(self, camera: CameraName) -> IImageBitmap: ...


class CameraIOStub(ICameraIO):
    def __init__(self):
        super().__init__()
        self.state, self.set_state, self.update_state, self.on_state_changed = SimpleObservableState.create(
            CameraIOState()
        )
        self.top_snapshot: IImageBitmap | None = None
        self.bottom_snapshot: IImageBitmap | None = None
        self.vision_snapshot: IImageBitmap | None = None

    @override
    def set_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls:
        raise NotImplementedError

    @override
    def take_snapshot(self, camera: CameraName) -> IImageBitmap:
        match camera:
            case "top":
                snapshot = self.top_snapshot
            case "bottom":
                snapshot = self.bottom_snapshot
            case "vision":
                snapshot = self.vision_snapshot

        if not snapshot:
            raise SnapshotError()

        return snapshot


class CameraIO(ICameraIO):
    def __init__(self):
        super().__init__()
        self._log = logging.bind(prefix="cameraio")

        self.state, _, self._update_state, self.on_state_changed = SimpleObservableState.create(CameraIOState())

        self.top_camera = ManagedCamera("top")
        self.bottom_camera = ManagedCamera("bottom")
        self.vision_stream = ManagedCamera("vision")

        self.cameras: dict[CameraName, ManagedCamera] = {
            "top": self.top_camera,
            "bottom": self.bottom_camera,
            "vision": self.vision_stream,
        }

        for cam in self.cameras.values():
            cam.on_state_changed(lambda _: self.update_state())

    def update_state(self):
        self._update_state(
            top=self.top_camera.state(),
            bottom=self.top_camera.state(),
            vision=self.top_camera.state(),
        )

    def startup(self):
        devices = self.list_devices()

        if devices:
            self._log.info("camera devices found:")
            for device in devices:
                self._log.info(f"- {device.path}: {device.name}")
        else:
            self._log.warning("no camera devices found")

        self._load_settings()
        self._start_streams()

    def shutdown(self):
        self._save_settings()
        self._log.debug("shutting down streams...")
        for cam in self.cameras.values():
            cam.stop_streaming()
        self._log.info("streams stopped")

    def list_devices(self) -> list[DeviceInfo]:
        devices = list_devices()
        self._update_state(devices=devices)
        return devices

    def set_settings(self, camera: CameraName, settings: CameraSettings):
        self.cameras[camera].set_settings(settings)

    def set_config(self, camera: CameraName, config: CameraConfig):
        self.cameras[camera].set_config(config)

    def set_transforms(self, camera: CameraName, transforms: CameraTransforms):
        return self.cameras[camera].set_transforms(transforms)

    @override
    def set_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls:
        return self.cameras[camera].set_controls(controls)

    @override
    def take_snapshot(self, camera: CameraName) -> IImageBitmap:
        return self.cameras[camera].take_snapshot()

    def _load_settings(self):
        self._log.info("loading settings...")

        section = settings.get_section("cameraio", {}).unwrap()

        for name, cam in self.cameras.items():
            cam_settings, err = model_validate_default(CameraSettings, section.get(name), DEFAULT_SETTINGS[name])
            if err:
                self._log.warning(f"couldn't load settings for {name} camera, using defaults", err=err)
            else:
                self._log.debug(f"loaded settings for {name} camera", settings=cam_settings)

            try:
                cam.set_settings(cam_settings)

            except CameraError as err:
                self._log.exception(f"failed to apply settings for {name} camera")

            else:
                self._log.success(f"loaded and applied settings for {name} camera")

    def _save_settings(self) -> settings.SettingsSection:
        data = {
            name: cam.get_settings().model_dump(mode="json", exclude_none=True) for name, cam in self.cameras.items()
        }
        data = settings.update_section("cameraio", data)
        return data

    def _start_streams(self):
        self._log.info("starting streams...")

        for _, cam in self.cameras.items():
            if cam.supports_streaming():
                cam.start_streaming()

        self._log.success("streams started")


if __name__ == "__main__":
    import time

    cameraio = CameraIO()

    cameraio.startup()

    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        pass
    finally:
        cameraio.shutdown()
