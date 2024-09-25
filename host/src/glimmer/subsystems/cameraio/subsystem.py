# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from typing import Any, Literal

import pydantic

from glimmer.common import logging
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.simulator import canvas2d
from glimmer.subsystems.settings.subsystem import UseSectionSetter, async_use_settings_section

from ._cameras import CameraManager, CameraSettings, CameraState, ControlValues, VirtualCamera

log = logging.bind(prefix="cameraio")


class CameraIOState(pydantic.BaseModel):
    top: CameraState = CameraState()
    bottom: CameraState = CameraState()
    vision: CameraState = CameraState()


class _CameraIOSubsystem:
    def __init__(self, context: IAsyncIOServiceContext, save_settings: UseSectionSetter):
        super().__init__()
        self.context = context
        self._save_settings = save_settings
        self.state = CameraIOState()

        self.vision_feed = CameraManager(name="vision")
        self.top_camera = CameraManager(name="top")
        self.bottom_camera = CameraManager(name="bottom")

        self.cameras = {
            c.name: c
            for c in [
                self.vision_feed,
                self.top_camera,
                self.bottom_camera,
            ]
        }

        for cam in self.cameras.values():
            cam.on_state_changed(self.update_state)

    def update_state(self, state: CameraState):
        if self.top_camera:
            self.state.top = self.top_camera.state
        if self.bottom_camera:
            self.state.bottom = self.bottom_camera.state
        if self.vision_feed:
            self.state.vision = self.vision_feed.state

        self.context.fire_event("cameraio.on_state_changed", self.state)

    async def run(self):
        async with asyncio.TaskGroup() as tg:
            for cam in self.cameras.values():
                tg.create_task(cam())

            tg.create_task(self._debug_task())

    async def handle_settings_changed(self, section: dict[str, Any]):
        defaults = dict(
            vision=dict(driver="virtual", port=9010),
            top=dict(driver="null"),
            bottom=dict(driver="null"),
        )

        for name, camera in self.cameras.items():
            settings_dict = section.get(name, defaults.get(name))

            try:
                settings = CameraSettings.model_validate(settings_dict)
            except pydantic.ValidationError as err:
                log.error(f"couldn't load settings for {name}", err=err)
                continue

            camera.handle_settings_changed(settings)

        log.success("passed all settings changes to camera managers")

    async def save_settings(self):
        await self._save_settings(
            dict(
                top=self.top_camera.settings.model_dump(),
                bottom=self.bottom_camera.settings.model_dump(),
                vision=self.bottom_camera.settings.model_dump(),
            )
        )

    async def write_controls(self, camera: Literal["top", "bottom", "vision"], values: ControlValues):
        camera_manager = self.cameras[camera]
        settings = camera_manager.settings.model_copy()
        settings.controls = values
        camera_manager.handle_settings_changed(settings)
        await self.save_settings()

    async def _debug_task(self):
        # TODO: This is debug code to help with testing out this subsystem

        # last_state = None
        frames = [_generate_frame(f"{n}") for n in range(1, 10)]
        frame_idx = 0

        while True:
            await asyncio.sleep(1)

            # if last_state != self.state:
            #     last_state = self.state.model_copy()
            #     log.info("cameraio state", state=last_state)

            if not isinstance(self.vision_feed.camera, VirtualCamera):
                continue

            frame = frames[frame_idx % len(frames)]
            await self.vision_feed.camera.send_frame(frame)
            frame_idx += 1


def _generate_frame(text: str):
    canvas = canvas2d.Canvas(640, 480)
    ctx = canvas.get_context()
    ctx.fill_style = (0, 1, 1, 1)
    ctx.fill_rect(0, 0, 640, 480)
    ctx.fill_style = (0, 0, 0, 1)
    ctx.fill_text(text, 100, 240)
    return canvas.as_jpeg()


def setup_subsystem(context: IAsyncIOServiceContext):
    listen_settings, save_settings = async_use_settings_section(context, "cameraio")
    subsystem = _CameraIOSubsystem(context, save_settings)

    context.async_run = subsystem.run

    listen_settings(subsystem.handle_settings_changed)

    # TODO: Handle listing devices

    context.register_command("cameraio.get_state", lambda: subsystem.state)
    context.register_command("cameraio.write_controls", subsystem.write_controls)
