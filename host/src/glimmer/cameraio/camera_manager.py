# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from asyncio import CancelledError
from typing import Literal

from glimmer.common import logging
from glimmer.common.aio.restartable import Restartable
from glimmer.common.pydantic import model_replace
from glimmer.common.simple_observable_state import SimpleObservableState

from .errors import CameraError
from .http_camera import HTTPCamera
from .null_camera import NullCamera
from .types import CameraControlValues, CameraDriverConfig, CameraManagerState, CameraSettings, CameraTransforms
from .ustreamer_camera import UstreamerCamera
from .virtual_camera import VirtualCamera

type CameraTypes = HTTPCamera | NullCamera | UstreamerCamera | VirtualCamera
type _SettingsChangeAction = Literal["driver", "controls", "transforms", "nothing"]


class CameraManager:
    def __init__(self, name: str):
        super().__init__()
        self.name: str = name
        self.camera: CameraTypes = NullCamera(name=name, settings=CameraSettings())

        self.state, self._set_state, self._update_state, self.on_state_changed = SimpleObservableState.create(
            CameraManagerState()
        )

        self._runner: Restartable
        self._log = logging.bind(prefix=f"cameraio:{name}:manager")

    # Public methods

    async def __call__(self):
        # Created here instead of constructor to bind to the proper event loop
        self._runner = Restartable(self._run)
        return await self._runner()

    async def set_settings(self, settings: CameraSettings) -> _SettingsChangeAction:
        action = self._determine_settings_change(settings)

        match action:
            case "nothing":
                self._log.debug("settings haven't changed, doing nothing")
            case "driver":
                await self.set_driver(settings.driver)
            case "controls":
                await self.set_controls(settings.controls)
            case "transforms":
                await self.set_transforms(settings.transforms)

        return action

    async def set_driver(self, driver: CameraDriverConfig):
        self._log.debug("driver config changed, restarting...", settings=driver.summary())

        settings = self._update_settings(driver=driver)
        await self._runner.restart(settings)

    async def set_controls(self, controls: CameraControlValues):
        self._log.debug("setting device controls...")

        try:
            await self.camera.set_controls(controls)
            self._log.success("wrote controls")
        except CameraError as err:
            self._log.warning("couldn't write controls", err=err)
            return

        self._update_settings(controls=controls)

    async def set_transforms(self, transforms: CameraTransforms):
        self._log.debug("updating transforms...")

        await self.camera.set_transforms(transforms)
        self._update_settings(transforms=transforms)

    # Internals

    async def _run(self, settings: CameraSettings):
        self._update_state(settings=settings)
        self._log.debug("starting camera...", settings=settings.driver.summary())

        # Create camera from settings
        self.camera = _create_camera_from_settings(self.name, settings)
        self.camera.on_state_changed(lambda state: self._update_state(camera=state))

        try:
            await self.camera.run()

        except CancelledError:
            self._log.debug(msg="exiting, cancelled")
            raise

        except Exception as err:
            self._log.error(msg="exiting via exception", err=err)
            raise

        self._log.debug(msg="exiting via return")

    def _determine_settings_change(self, new_settings: CameraSettings) -> _SettingsChangeAction:
        current_settings = self.state().settings

        if not self._runner.is_running():
            # If the camera isn't running, always try to restart it. This handles the case where the settings didn't
            # change, but the user hit "save" to try to get a camera to re-connect.
            return "driver"

        if current_settings == new_settings:
            return "nothing"

        if current_settings.driver != new_settings.driver:
            return "driver"

        if current_settings.controls != new_settings.controls:
            return "controls"

        if current_settings.transforms != new_settings.transforms:
            return "transforms"

        # If for some reason we make it here, just restart the whole camera.
        return "driver"

    def _update_settings(self, **kwargs):
        settings = self.state().settings
        settings = model_replace(settings, **kwargs)
        self._update_state(settings=settings)
        return settings


def _create_camera_from_settings(name: str, settings: CameraSettings) -> CameraTypes:
    match settings.driver.driver:
        case "null":
            return NullCamera(name, settings)
        case "http":
            return HTTPCamera(name, settings)
        case "virtual":
            return VirtualCamera(name, settings)
        case "ustreamer":
            return UstreamerCamera(name, settings)
