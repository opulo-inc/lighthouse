# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.common import canvas2d, logging
from glimmer.common.events import Emitter, Event

from .types import (
    CameraImageTransforms,
    CameraSettings,
    CameraState,
    Controls,
    ControlsNotSupportedError,
    ControlValues,
    ICamera,
)


class BaseCamera(ICamera):
    def __init__(self, name: str, settings: CameraSettings, **kwargs):
        super().__init__()
        self.name = name
        self.settings = settings
        self.state = CameraState(**kwargs)
        self._on_state_changed = Emitter[CameraState]()
        self.on_state_changed: Event[CameraState] = self._on_state_changed.event
        self.log = logging.bind(prefix=f"cameraio:{self.name}")

    def reset_state(self):
        self.state.reset()
        self._on_state_changed.fire(self.state)

    def update_state(self, **kwargs):
        self.state = self.state.model_copy(update=kwargs)
        self._on_state_changed.fire(self.state)

    @override
    async def read_controls(self) -> Controls:
        raise ControlsNotSupportedError()

    @override
    async def write_controls(self, values: ControlValues) -> Controls:
        raise ControlsNotSupportedError()

    @override
    async def set_transforms(self, transforms: CameraImageTransforms):
        self.update_state(transforms=transforms)

    def apply_image_transforms(self, snapshot: bytes) -> bytes:
        if self.settings.transforms.is_default:
            return snapshot

        img = canvas2d.ImageBitmap.load(snapshot)
        img = canvas2d.transform_image(img, self.settings.transforms.to_image_transforms())
        return img.encode("jpg")
