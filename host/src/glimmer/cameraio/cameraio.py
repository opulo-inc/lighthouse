# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, Protocol, override

import pydantic

from glimmer.cameraio.types import CameraControls
from glimmer.cameraio.virtual_streamer import VirtualStreamer
from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.simple_observable_state import SimpleObservableState

from .errors import CameraError, SnapshotError
from .managed_camera import ManagedCamera
from .types import CameraConfig, CameraControlValues, CameraSettings, CameraState, CameraTransforms
from .v4l2 import DeviceInfo, list_devices

type CameraName = Literal["top", "bottom", "vision"]
CAMERA_NAMES: Sequence[CameraName] = (
    "top",
    "bottom",
    "vision",
)


class CameraIOSettings(pydantic.BaseModel):
    top: CameraSettings = pydantic.Field(
        default_factory=lambda: CameraSettings(config=CameraConfig(type="null", port=9011))
    )
    bottom: CameraSettings = pydantic.Field(
        default_factory=lambda: CameraSettings(config=CameraConfig(type="null", port=9012))
    )
    vision: CameraSettings = pydantic.Field(
        default_factory=lambda: CameraSettings(config=CameraConfig(type="virtual", port=9010))
    )


class CameraIOState(pydantic.BaseModel):
    top: CameraState = pydantic.Field(default_factory=CameraState)
    bottom: CameraState = pydantic.Field(default_factory=CameraState)
    vision: CameraState = pydantic.Field(default_factory=CameraState)
    devices: list[DeviceInfo] = pydantic.Field(default_factory=list)


class ICameraIO(Protocol):
    def startup(self): ...
    def shutdown(self): ...
    def state(self) -> CameraIOState: ...
    def set_camera_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls: ...
    def take_snapshot(self, camera: CameraName) -> IImageBitmap: ...
    def set_vision_snapshot(self, snapshot: IImageBitmap): ...
    def get_vision_snapshot_url(self) -> str | None: ...

    # TODO: Having the virtual vision camera here is pretty icky, it should probably just be its own module/worker.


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
            case "vision":
                snapshot = self.vision_snapshot

        if not snapshot:
            raise SnapshotError()

        return snapshot

    @override
    def set_vision_snapshot(self, snapshot: IImageBitmap):
        raise NotImplementedError

    @override
    def get_vision_snapshot_url(self):
        raise NotImplementedError


class CameraIO(ICameraIO):
    def __init__(self, settings: CameraIOSettings | None = None):
        super().__init__()
        self._log = logging.bind(prefix="cameraio")

        self.state, _, self._update_state, self.on_state_changed = SimpleObservableState.create(CameraIOState())

        self.top_camera = ManagedCamera("top")
        self.bottom_camera = ManagedCamera("bottom")
        self.vision_stream = ManagedCamera("vision")

        for cam in self.cameras():
            cam.on_state_changed(lambda _: self.update_state())

        if settings is None:
            settings = CameraIOSettings()
        self._settings = settings

    def cameras(self):
        return (self.top_camera, self.bottom_camera, self.vision_stream)

    def get_camera(self, name: CameraName):
        match name:
            case "top":
                return self.top_camera
            case "bottom":
                return self.bottom_camera
            case "vision":
                return self.vision_stream

    def update_state(self):
        self._update_state(
            top=self.top_camera.state(),
            bottom=self.bottom_camera.state(),
            vision=self.vision_stream.state(),
        )

    @override
    def startup(self):
        self._autoconfig_simulator_cameras()
        self._autoconfig_usb_cameras()
        self.apply_settings()
        self._start_streams()

    @override
    def shutdown(self):
        self._log.debug("shutting down streams...")
        for cam in self.cameras():
            cam.stop_streaming()
        self._log.info("streams stopped")

    def _autoconfig_simulator_cameras(self):
        from glimmer import simulator  # noqa: PLC0415 - required to avoid circular imports

        if not (instance := simulator.get_running_instance()):
            return

        self._log.success(
            "found simulator, using simulated cameras",
            top=instance.top_camera_url,
            bottom=instance.bottom_camera_url,
        )
        self._settings.top = CameraSettings(config=CameraConfig(type="external", url=instance.top_camera_url))
        self._settings.bottom = CameraSettings(config=CameraConfig(type="external", url=instance.bottom_camera_url))

    def _autoconfig_usb_cameras(self):
        # TODO: This part is very lumen-specific, maybe it makes sense elsewhere?
        if not (devices := self.list_devices()):
            self._log.warning("no camera devices found")
            return

        self._log.info("camera devices found:")
        for device in devices:
            self._log.info(f"- {device.path}: {device.name}")

        self._autoconfig_one_usb_camera(devices, self._settings.top.config, "top")
        self._autoconfig_one_usb_camera(devices, self._settings.bottom.config, "bottom")

    def _autoconfig_one_usb_camera(self, devices: list[DeviceInfo], config: CameraConfig, name: str):
        if config.type == "ustreamer" and not config.device:
            for device in devices:
                if name in device.name.lower():
                    config.device = device.path
                    self._log.success(f"automatically assigned {device.path} ({device.name}) to {name} camera")
                    break
        if not config.device:
            self._log.error(f"no device configured for {name} camera and no device could be automatically assigned")
            config.type = "null"
        return config

    def apply_settings(self):
        self._log.info("applying settings...")

        items: list[tuple[ManagedCamera, CameraSettings]] = [
            (self.top_camera, self._settings.top),
            (self.bottom_camera, self._settings.bottom),
            (self.vision_stream, self._settings.vision),
        ]
        for camera, settings in items:
            try:
                camera.set_settings(settings)

            except CameraError:
                self._log.exception(f"failed to apply settings for {camera.name} camera")

            else:
                self._log.success(f"applied settings for {camera.name} camera")

        self._log.success("settings applied")

    def get_settings(self):
        self._settings.top = self.top_camera.get_settings()
        self._settings.bottom = self.bottom_camera.get_settings()
        self._settings.vision = self.vision_stream.get_settings()
        return self._settings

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

    @override
    def set_vision_snapshot(self, snapshot: IImageBitmap):
        # TODO: Having the virtual vision camera here is pretty icky, it should probably just be its own module/worker.
        streamer = self.vision_stream.camera._streamer  # pyright: ignore[reportPrivateUsage]
        assert isinstance(streamer, VirtualStreamer)
        streamer.send_frame(snapshot.encode("jpeg", quality=80))

    @override
    def get_vision_snapshot_url(self) -> str | None:
        return self.vision_stream.state().snapshot_url

    def _start_streams(self):
        self._log.info("starting streams...")

        for cam in self.cameras():
            if cam.supports_streaming():
                cam.start_streaming()

        self._log.success("streams started")
