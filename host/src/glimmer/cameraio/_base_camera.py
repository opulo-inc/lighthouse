# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.common import canvas2d, logging
from glimmer.common.simple_observable_state import SimpleObservableState

from .errors import ControlsNotSupportedError
from .types import CameraControls, CameraControlValues, CameraSettings, CameraState, CameraTransforms, ICamera


class BaseCamera(ICamera):
    def __init__(self, name: str, settings: CameraSettings):
        super().__init__()
        self.name = name
        self.settings = settings
        self.log = logging.bind(prefix=f"cameraio:{self.name}")
        self.state, self.set_state, self.update_state, self.on_state_changed = SimpleObservableState.create(
            CameraState()
        )
        self.reset_state()

    def reset_state(self):
        self.set_state(CameraState(device=self.settings.driver.summary()))

    @override
    async def get_controls(self) -> CameraControls:
        raise ControlsNotSupportedError()

    @override
    async def set_controls(self, values: CameraControlValues) -> CameraControls:
        raise ControlsNotSupportedError()

    @override
    async def set_transforms(self, transforms: CameraTransforms):
        self.settings.transforms = transforms
        self.update_state(transforms=transforms)

    def apply_image_transforms(self, snapshot: bytes) -> bytes:
        transforms = self.state().transforms
        if transforms.is_default:
            return snapshot

        img = canvas2d.ImageBitmap.load(snapshot)
        img = canvas2d.transform_image(img, transforms.to_image_transforms())
        return img.encode("jpg")
