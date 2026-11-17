# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.pydantic_ext import model_replace
from glimmer.common.simple_observable_state import SimpleObservableState

from .builders import apply_settings_or_replace_camera, create_null_camera
from .camera import Camera
from .types import (
    CameraConfig,
    CameraControls,
    CameraControlValues,
    CameraSettings,
    CameraState,
    CameraTransforms,
    ICamera,
)


class ManagedCamera(ICamera):
    """A wrapper over Camera that adds in "settings" functionality, allowing it to be used as a long-lived instance.

    ManagedCamera keeps track of an internal, emphermal Camera instance. Whenever the settings change (via
    `set_settings()` or `set_config()`), it figures out the best way to apply them:

    - If only the transforms or controls change, it keeps the current camera instance and just applies them via
      `Camera.set_transform()` and `Camera.set_controls()`.
    - If the configuration changes, it will cleanup and destroy the current camera instance and create a new one using
      the new configuration.
    """

    # NOTE(theacodes): I'm not sure how much love I have for this class. It helps keep the `Camera` class simple and
    # allows it to be oblivious to concrete ICameraStreamer, ICameraSnapshotter, and ICameraController implementations.
    # It is mostly a Proxy/Decorator-style class, and it would be just as  possible and cromulent to roll this all into
    # the Camera class. 🤷‍♀️

    def __init__(self, name: str, port: int):
        super().__init__()
        self.name: str = name
        self.port: int = port
        self._settings = CameraSettings()
        self._log = logging.named(f"cameraio:{name}:manager")

        self.state, self._set_state, _, self.on_state_changed = SimpleObservableState.create(CameraState())

        self.camera: Camera = create_null_camera(self.name, self._settings.config)
        self._remove_listener = None
        self._attach_listeners()

    def _attach_listeners(self):
        if self._remove_listener:
            self._remove_listener()

        self._remove_listener = self.camera.on_state_changed(self._set_state)
        self._set_state(self.camera.state())

    def get_settings(self) -> CameraSettings:
        state = self.camera.state()
        self._settings = self._settings.replace_from_camera_state(state)
        return self._settings

    def set_settings(self, settings: CameraSettings):
        self._log.debug("applying settings...")
        self._settings = settings.model_copy(deep=True)

        self.camera, replaced = apply_settings_or_replace_camera(self.camera, self.port, settings)

        if replaced:
            self._log.debug("config changed, re-created camera", config=self.camera.state().config.summary)
            self._attach_listeners()

        if self.camera.supports_streaming() and not self.camera.is_streaming():
            self._log.info("starting stream...")
            self.camera.start_streaming()
            self._log.info(f"streaming to {self.camera.state().stream_url}")

    def set_config(self, config: CameraConfig) -> None:
        settings = model_replace(self._settings, config=config)
        self.set_settings(settings)

    @override
    def supports_streaming(self) -> bool:
        return self.camera.supports_streaming()

    @override
    def supports_controls(self) -> bool:
        return self.camera.supports_controls()

    @override
    def is_streaming(self) -> bool:
        return self.camera.is_streaming()

    @override
    def start_streaming(self) -> None:
        return self.camera.start_streaming()

    @override
    def stop_streaming(self) -> None:
        return self.camera.stop_streaming()

    @override
    def list_controls(self) -> CameraControls:
        return self.camera.list_controls()

    @override
    def set_controls(self, values: CameraControlValues, *, force_all: bool = False) -> CameraControls:
        return self.camera.set_controls(values, force_all=force_all)

    @override
    def set_transforms(self, transforms: CameraTransforms) -> None:
        return self.camera.set_transforms(transforms)

    @override
    def take_snapshot(self) -> IImageBitmap:
        return self.camera.take_snapshot()
