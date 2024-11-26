# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from asyncio import CancelledError
from typing import Literal

from glimmer.common import logging
from glimmer.common.aio.restartable import Restartable
from glimmer.common.simple_observable_state import SimpleObservableState

from .errors import CameraError
from .http_camera import HTTPCamera
from .null_camera import NullCamera
from .types import CameraImageTransforms, CameraManagerState, CameraSettings, CameraState, ControlValues
from .ustreamer_camera import UstreamerCamera
from .virtual_camera import VirtualCamera

type CameraTypes = HTTPCamera | NullCamera | UstreamerCamera | VirtualCamera
type _RestartAction = Literal["device", "controls", "transforms", "nothing"]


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

    async def handle_settings_changed(self, settings: CameraSettings) -> _RestartAction:
        action = self._determine_restart_action(settings)

        match action:
            case "nothing":
                self._log.debug("settings haven't changed, doing nothing")
            case "device":
                self._log.debug("device settings changed, restarting", settings=settings.summary())
                await self._runner.restart(settings)
            case "controls":
                await self.write_controls(settings.controls)
            case "transforms":
                await self.set_transforms(settings.transforms)

        self._update_state(settings=settings)
        return action

    async def write_controls(self, values: ControlValues):
        self._log.debug("applying device controls")
        await self._runner.create_task(self._try_write_controls(values))

    async def set_transforms(self, transforms: CameraImageTransforms):
        self._log.debug("updating transforms")
        await self._runner.create_task(self._try_set_transforms(transforms))

    # Internals

    def _handle_camera_state_changed(self, state: CameraState):
        self._update_state(camera=state)

    async def _run(self, settings: CameraSettings):
        self._update_state(settings=settings)
        self._log.debug("starting camera", settings=settings.summary())

        # Create camera from settings
        self.camera = _create_camera_from_settings(self.name, settings)
        self.camera.on_state_changed(self._handle_camera_state_changed)

        try:
            await self.camera.run()

        except CancelledError:
            self._log.debug(msg="exiting, cancelled")
            raise

        except Exception as err:
            self._log.error(msg="exiting via exception", err=err)
            raise

        self._log.debug(msg="exiting via return")

    async def _try_write_controls(self, values: ControlValues):
        try:
            await self.camera.write_controls(values)
            self._log.success("wrote controls")
        except CameraError as err:
            self._log.warning("couldn't write controls", err=err)
            return

        settings = self.state().settings
        settings.controls = values
        self._update_state(settings=settings)

    async def _try_set_transforms(self, transforms: CameraImageTransforms):
        try:
            await self.camera.set_transforms(transforms)
        except CameraError as err:
            self._log.warning("couldn't set transforms", err=err)
            return

    def _determine_restart_action(self, new_settings: CameraSettings) -> _RestartAction:
        if not self._runner.is_running():
            return "device"

        current_settings = self.state().settings

        if current_settings == new_settings:
            return "nothing"

        changed = current_settings.compare(new_settings)

        if changed == {"controls"}:
            return "controls"

        if changed == {"transforms"}:
            return "transforms"

        return "device"


def _create_camera_from_settings(name: str, settings: CameraSettings) -> CameraTypes:
    match settings.driver:
        case "null":
            return NullCamera(name, settings)
        case "http":
            return HTTPCamera(name, settings)
        case "virtual":
            return VirtualCamera(name, settings)
        case "ustreamer":
            return UstreamerCamera(name, settings)
