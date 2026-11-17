# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import os
from typing import Literal, Protocol, override

import pydantic

from glimmer.cameraio.types import CameraControls
from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.events import IListenable
from glimmer.common.simple_observable_state import SimpleObservableState

from .errors import CameraError, SnapshotError
from .managed_camera import ManagedCamera
from .types import CameraConfig, CameraControlValues, CameraSettings, CameraState, CameraTransforms
from .v4l2 import DeviceInfo, list_devices

type CameraName = Literal["top", "bottom"]


_TOP_PORT = int(os.environ.get("GLIMMER_TOP_CAMERA_PORT", "8101"))
_BOTTOM_PORT = int(os.environ.get("GLIMMER_BOTTOM_CAMERA_PORT", "8102"))


class CameraIOSettings(pydantic.BaseModel):
    top: CameraSettings = pydantic.Field(default_factory=lambda: CameraSettings(config=CameraConfig(type="null")))
    bottom: CameraSettings = pydantic.Field(default_factory=lambda: CameraSettings(config=CameraConfig(type="null")))


class CameraIOState(pydantic.BaseModel):
    top: CameraState = pydantic.Field(default_factory=CameraState)
    bottom: CameraState = pydantic.Field(default_factory=CameraState)
    devices: list[DeviceInfo] = pydantic.Field(default_factory=list)


class ICameraIO(Protocol):
    on_state_changed: IListenable[CameraIOState]

    def startup(self): ...
    def shutdown(self): ...
    def state(self) -> CameraIOState: ...
    def set_camera_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls: ...
    def take_snapshot(self, camera: CameraName) -> IImageBitmap: ...
    def apply_settings(self, settings: CameraIOSettings | None = None): ...
    def connect_camera(self, camera_name: CameraName, device: str | None) -> CameraState: ...
    def list_devices(self) -> list[DeviceInfo]: ...


class CameraIOStub(ICameraIO):
    def __init__(self):
        super().__init__()
        self.state, _, self.update_state, self.on_state_changed = SimpleObservableState.create(CameraIOState())
        self.top_snapshot: IImageBitmap | None = None
        self.bottom_snapshot: IImageBitmap | None = None

    @override
    def startup(self):
        pass

    @override
    def shutdown(self):
        pass

    @override
    def set_camera_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls:
        raise NotImplementedError

    @override
    def take_snapshot(self, camera: CameraName) -> IImageBitmap:
        match camera:
            case "top":
                snapshot = self.top_snapshot
            case "bottom":
                snapshot = self.bottom_snapshot

        if not snapshot:
            raise SnapshotError()

        return snapshot

    @override
    def list_devices(self):
        return []

    @override
    def connect_camera(self, camera_name: CameraName, device: str | None) -> CameraState:
        raise NotImplementedError

    @override
    def apply_settings(self, settings: CameraIOSettings | None = None):
        raise NotImplementedError


class CameraIO(ICameraIO):
    def __init__(self, settings: CameraIOSettings | None = None):
        super().__init__()
        self._log = logging.named("cameraio")

        self.state, _, self._update_state, self.on_state_changed = SimpleObservableState.create(CameraIOState())

        self.top_camera = ManagedCamera("top", port=_TOP_PORT)
        self.bottom_camera = ManagedCamera("bottom", port=_BOTTOM_PORT)

        for cam in self.cameras():
            cam.on_state_changed(lambda _: self.update_state())

        if settings is None:
            settings = CameraIOSettings()
        self._settings = settings

    def cameras(self):
        return (self.top_camera, self.bottom_camera)

    def get_camera(self, name: CameraName):
        match name:
            case "top":
                return self.top_camera
            case "bottom":
                return self.bottom_camera

    def update_state(self):
        self._update_state(
            top=self.top_camera.state(),
            bottom=self.bottom_camera.state(),
        )

    @override
    def startup(self):
        pass

    @override
    def shutdown(self):
        self._log.debug("shutting down streams...")
        for cam in self.cameras():
            cam.stop_streaming()
        self._log.info("streams stopped")

    @override
    def apply_settings(self, settings: CameraIOSettings | None = None):
        if settings is not None:
            self._settings = settings

        self._log.info("applying settings...")

        items = [
            (self.top_camera, self._settings.top),
            (self.bottom_camera, self._settings.bottom),
        ]
        for camera, cam_settings in items:
            try:
                camera.set_settings(cam_settings)

            except CameraError:
                self._log.exception(f"failed to apply settings for {camera.name} camera")

            else:
                self._log.success(f"applied settings for {camera.name} camera")

        self._log.success("settings applied")

    def get_settings(self):
        self._settings.top = self.top_camera.get_settings()
        self._settings.bottom = self.bottom_camera.get_settings()
        return self._settings

    @override
    def connect_camera(self, camera_name: CameraName, device: str | None) -> CameraState:
        # TODO: This is very goofy. It's mostly here to make sure the setup wizard can attempt to connect to cameras.
        # It goes through the settings route so that camera discovery still works.
        # add it to the long list of weird stuff in cameraio.
        settings = self.get_settings()

        match camera_name:
            case "top":
                cam = self.top_camera
                cam_settings = settings.top
            case "bottom":
                cam = self.bottom_camera
                cam_settings = settings.bottom
            case _:
                msg = f"invalid camera name {camera_name}"
                raise ValueError(msg)

        if cam_settings.config.type == "external":
            self._log.warn(f"{camera_name} is attached to simulator camera, not changing device")
            return cam.state()

        cam_settings.config.type = "ustreamer"
        cam_settings.config.device = device

        self.apply_settings(settings)

        if cam.supports_streaming() and not cam.is_streaming():
            self._log.info(f"starting stream for {camera_name} camera")
            cam.start_streaming()

        return cam.state()

    @override
    def list_devices(self) -> list[DeviceInfo]:
        devices = list_devices()
        self._update_state(devices=devices)
        return devices

    def set_camera_settings(self, camera: CameraName, settings: CameraSettings):
        camera_ = self.get_camera(camera)
        camera_.set_settings(settings)

    def set_camera_config(self, camera: CameraName, config: CameraConfig):
        camera_ = self.get_camera(camera)
        camera_.set_config(config)

    def set_camera_transforms(self, camera: CameraName, transforms: CameraTransforms):
        camera_ = self.get_camera(camera)
        camera_.set_transforms(transforms)

    @override
    def set_camera_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls:
        camera_ = self.get_camera(camera)
        return camera_.set_controls(controls)

    @override
    def take_snapshot(self, camera: CameraName) -> IImageBitmap:
        camera_ = self.get_camera(camera)
        return camera_.take_snapshot()
