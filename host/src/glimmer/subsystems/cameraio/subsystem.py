# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from typing import Any, Literal

import pydantic

from glimmer.common import canvas2d, logging
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.subsystems.cameraio._cameras.types import CameraManagerState
from glimmer.subsystems.cameraio._v4l2 import DeviceInfo, list_devices
from glimmer.subsystems.settings.subsystem import UseSectionSetter, async_use_settings_section

from ._cameras import CameraManager, CameraSettings, ControlValues, VirtualCamera

log = logging.bind(prefix="cameraio")


class CameraIOState(pydantic.BaseModel):
    top: CameraManagerState = pydantic.Field(default_factory=CameraManagerState)
    bottom: CameraManagerState = pydantic.Field(default_factory=CameraManagerState)
    vision: CameraManagerState = pydantic.Field(default_factory=CameraManagerState)

    devices: list[DeviceInfo] = pydantic.Field(default_factory=list)


class _CameraIOSubsystem:
    def __init__(self, context: IAsyncIOServiceContext, save_settings: UseSectionSetter):
        super().__init__()
        self.context = context
        self._save_settings = save_settings
        self.state = CameraIOState()

        self.vision_feed_mgr = CameraManager(name="vision")
        self.top_camera_mgr = CameraManager(name="top")
        self.bottom_camera_mgr = CameraManager(name="bottom")

        self.camera_mgrs = {
            c.name: c
            for c in [
                self.vision_feed_mgr,
                self.top_camera_mgr,
                self.bottom_camera_mgr,
            ]
        }

        for mgr in self.camera_mgrs.values():
            mgr.on_state_changed(self.update_state)

    def update_state(self, state: CameraManagerState | None = None):
        if self.top_camera_mgr:
            self.state.top = self.top_camera_mgr.state
        if self.bottom_camera_mgr:
            self.state.bottom = self.bottom_camera_mgr.state
        if self.vision_feed_mgr:
            self.state.vision = self.vision_feed_mgr.state

        self.context.fire_event("cameraio.on_state_changed", self.state)

    async def run(self):
        async with asyncio.TaskGroup() as tg:
            devices = await self.list_devices()
            log.info("camera devices found:")
            for device in devices:
                log.info(f"- {device.path}: {device.name}")

            for mgr in self.camera_mgrs.values():
                tg.create_task(mgr())

            tg.create_task(self._debug_task())

    async def handle_settings_changed(self, section: dict[str, Any]):
        defaults = dict(
            vision=dict(driver="virtual", port=9010),
            top=dict(driver="null"),
            bottom=dict(driver="null"),
        )

        for name, mgr in self.camera_mgrs.items():
            settings_dict = section.get(name, defaults.get(name))

            try:
                settings = CameraSettings.model_validate(settings_dict)
            except pydantic.ValidationError as err:
                log.error(f"couldn't load settings for {name}", err=err)
                continue

            mgr.handle_settings_changed(settings)

        log.success("passed all settings changes to camera managers")

    async def save_settings(self):
        await self._save_settings(
            dict(
                top=self.top_camera_mgr.state.settings.model_dump(),
                bottom=self.bottom_camera_mgr.state.settings.model_dump(),
                vision=self.vision_feed_mgr.state.settings.model_dump(),
            )
        )

    async def apply_settings(
        self, camera: Literal["top", "bottom", "vision"], settings: CameraSettings
    ) -> CameraSettings:
        mgr = self.camera_mgrs[camera]

        if not settings.controls:
            settings.controls = mgr.state.settings.controls

        mgr.handle_settings_changed(settings)

        await self.save_settings()

        return settings

    async def write_controls(self, camera: Literal["top", "bottom", "vision"], values: ControlValues):
        mgr = self.camera_mgrs[camera]
        await mgr.write_controls(values)
        await self.save_settings()

    async def list_devices(self) -> list[DeviceInfo]:
        devices = list_devices()
        self.state.devices = devices
        self.update_state()
        return devices

    async def get_snapshot(self, camera: Literal["top", "bottom", "vision"]) -> bytes | None:
        mgr = self.camera_mgrs[camera]
        result = await mgr.camera.snapshot()
        return result.unwrap()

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

            if not isinstance(self.vision_feed_mgr.camera, VirtualCamera):
                continue

            frame = frames[frame_idx % len(frames)]
            await self.vision_feed_mgr.camera.send_frame(frame)
            frame_idx += 1


def _generate_frame(text: str):
    canvas = canvas2d.SkiaCanvas(640, 480)
    ctx = canvas.get_context()
    ctx.fill_style = (0, 1, 1, 1)
    ctx.fill_rect(0, 0, 640, 480)
    ctx.fill_style = (0, 0, 0, 1)
    ctx.fill_text(text, 100, 240)
    return canvas.get_snapshot().as_jpeg()


def setup_subsystem(context: IAsyncIOServiceContext):
    listen_settings, save_settings = async_use_settings_section(context, "cameraio")
    subsystem = _CameraIOSubsystem(context, save_settings)

    context.run_soon(subsystem.run())

    listen_settings(subsystem.handle_settings_changed)

    context.register_command("cameraio.get_state", lambda: subsystem.state)
    context.register_command("cameraio.write_controls", subsystem.write_controls)
    context.register_command("cameraio.list_devices", subsystem.list_devices)
    context.register_command("cameraio.apply_settings", subsystem.apply_settings)
    context.register_command("cameraio.get_snapshot", subsystem.get_snapshot)
