# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from glimmer.cameraio import CameraControlValues
from glimmer.common.geometry import (
    CameraPose,
    ImageSize,
    Vec2,
)


@dataclass(kw_only=True)
class Camera:
    _xy: Callable[..., Vec2] = Vec2.zero

    image_size: ImageSize = (1280, 720)
    pixels_per_mm: float = 100
    flip_y: bool = True
    settle_time: float = 0
    controls: CameraControlValues = field(default_factory=CameraControlValues)

    # optional filters that help approximate the "real" camera.
    gamma: float | Literal[False] = False
    shot_noise: float | Literal[False] = False
    gaussian_noise: float | Literal[False] = False
    speckle_noise: float | Literal[False] = False

    @classmethod
    def create_top(cls, xy: Callable[..., Vec2], **kwargs) -> Camera:
        return cls(
            **kwargs,
            _xy=xy,
            image_size=(1280, 720),
            pixels_per_mm=77,
            flip_y=True,
        )

    @classmethod
    def create_bottom(cls, **kwargs) -> Camera:
        return cls(
            **kwargs,
            _xy=lambda: Vec2(200, 150),
            image_size=(1280, 720),
            pixels_per_mm=31,
            flip_y=True,
            # NOTE: This is an empirical value that works well enough for simulating the bottom camera, we could
            # get fancier and change this with the camera control's exposure.
            gamma=1.8,
            # shot_noise=0.05,
            # gaussian_noise=0.01,
            # speckle_noise=0.02,
        )

    def xy(self) -> Vec2:
        return self._xy()

    def pose(self) -> CameraPose:
        return CameraPose.create_from_known_properties(
            position=self.xy(),
            image_size=self.image_size,
            pixels_per_mm=self.pixels_per_mm,
            flip_y=self.flip_y,
        )
