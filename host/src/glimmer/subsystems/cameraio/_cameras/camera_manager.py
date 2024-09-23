# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from asyncio import CancelledError

from glimmer.common import logging
from glimmer.common.aio.restartable import Restartable
from glimmer.common.events import Emitter, Event

from .http_camera import HTTPCamera
from .null_camera import NullCamera
from .types import CameraSettings, CameraState
from .ustreamer_camera import UstreamerCamera
from .virtual_camera import VirtualCamera

type CameraTypes = HTTPCamera | NullCamera | UstreamerCamera | VirtualCamera


class CameraManager:
    def __init__(self, name: str):
        super().__init__()
        self.name: str = name
        self.camera: CameraTypes = NullCamera(name=name, settings=CameraSettings())
        self.settings = CameraSettings()
        self._on_state_changed = Emitter[CameraState]()
        self.on_state_changed: Event[CameraState] = self._on_state_changed.event
        self._runner: Restartable
        self._log = logging.bind(prefix=f"cameraio:{name}:manager")

    # Public methods

    @property
    def state(self):
        return self.camera.state

    async def __call__(self):
        # Created here instead of constructor to bind to the proper event loop
        self._runner = Restartable(self._run)
        return await self._runner()

    def handle_settings_changed(self, settings: CameraSettings) -> bool:
        # Check if the device settings are different. If so, the Camera needs to be restarted.
        did_restart = self._maybe_restart(settings)

        if did_restart:  # noqa: SIM103
            return True

        # TODO: Update controls?
        # self._maybe_update_controls(settings)

        return False

    # Internals

    async def _run(self, settings: CameraSettings):
        self.settings = settings
        self._log.debug("starting camera", settings=self.settings.summary())

        # Create camera from settings
        self.camera = _create_camera_from_settings(self.name, self.settings)
        self.camera.on_state_changed(self._handle_camera_state_changed)

        try:
            result = await self.camera.run()
            self._log.error(msg="camera.run() returned", result=result)

        except CancelledError:
            self._log.debug(msg="exiting, cancelled")
            raise

        except Exception as err:
            self._log.error(msg="exiting via exception", err=err)
            raise

        self._log.debug(msg="exiting via return")

    def _handle_camera_state_changed(self, state: CameraState):
        self._on_state_changed.fire(state)

    def _maybe_restart(self, new_settings: CameraSettings):
        if self._runner.is_running() and self.camera.settings == new_settings:
            self._log.debug("settings haven't changed, doing nothing")
            return False

        self._log.debug("applying new device settings", settings=new_settings.summary())

        self._runner.restart(new_settings)

        return True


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
