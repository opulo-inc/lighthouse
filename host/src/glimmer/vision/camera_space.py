# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Camera space and coordinate systems.

This helps translating between the camera image coordinate space and the machine (world) coordinate space.

Generally speaking:

- The image space is in *pixels* and has `(0, 0)` as the **top left** corner and `(w, h)` as the bottom right. That
  means Y increases as you move _downwards_.
- The machine (or world) space is in *millimeters* and has `(0, 0)` at the **bottom left** corner and `(w, h)` as the
  top right. That means Y increases as you move _upwards_.

Refs:
- https://en.wikipedia.org/wiki/Camera_matrix
- https://en.wikipedia.org/wiki/Camera_resectioning
"""

from functools import cached_property
from typing import Self

import numpy as np
import pydantic

from glimmer.common.math import Matrix3, Vec2D
from glimmer.vision.annotation import Annotator

type ImageSize = tuple[int, int]
_720P: ImageSize = (1280, 720)


class CameraSpace(pydantic.BaseModel):
    matrix: Matrix3
    """This is the _normalized camera matrix_ which transforms world to camera space."""

    image_size: tuple[int, int]

    @classmethod
    def create_passthrough(cls, *, image_size: ImageSize = _720P) -> Self:
        """Creates a 'passthrough' camera space, where all transformations are essentially no-ops- pixels per mm is 1,
        world and image space are identical."""
        return cls(matrix=Matrix3.identity(), image_size=image_size)

    @classmethod
    def create_from_known_properties(
        cls,
        *,
        image_size: ImageSize = _720P,
        world_location: Vec2D | None = None,
        pixels_per_mm: float = 1,
        flip_y: bool = True,
    ) -> Self:
        """Creates a camera space using known basic properties about the camera, specifically its pixels / mm.

        If world location isn't specified, world coordinates will represent locations relative to camera's center. If
        it is specified, world coordinates will represent absolute locations.

        `flip_y` is almost always necessary since machine coordinates have y+ pointing up, whereas images have y+
        pointing down.
        """
        if world_location is None:
            world_location = Vec2D(0, 0)

        matrix = (
            Matrix3.identity()
            @ Matrix3.translation(image_size[0] / 2, image_size[1] / 2)
            @ Matrix3.scaling(pixels_per_mm, pixels_per_mm)
            @ Matrix3.scaling(1, -1 if flip_y else 1)
            @ Matrix3.translation(*world_location.scale(-1))
        )
        return cls(matrix=matrix, image_size=image_size)

    @pydantic.computed_field
    @cached_property
    def matrix_inverse(self) -> Matrix3:
        return self.matrix.inverse()

    @pydantic.computed_field
    @cached_property
    def image_center(self) -> Vec2D:
        return Vec2D(self.image_size[0] / 2, self.image_size[1] / 2)

    @pydantic.computed_field
    @cached_property
    def pixels_per_mm(self) -> float:
        return float(np.mean(np.abs([self.matrix[0], self.matrix[4]])))

    @pydantic.computed_field
    @cached_property
    def world_location(self) -> Vec2D:
        return self.image_to_world(*self.image_center)

    def image_to_world(self, x: float, y: float) -> Vec2D:
        return self.matrix_inverse @ Vec2D(x, y)

    def world_to_image(self, x: float, y: float) -> Vec2D:
        return self.matrix @ Vec2D(x, y)

    def pixels_to_mm(self, px: float) -> float:
        return px / self.pixels_per_mm

    def mm_to_pixels(self, mm: float) -> float:
        return mm * self.pixels_per_mm

    def __annotate__(self, annotations: Annotator, **kwargs):
        # Avoid having the grid be far too dense for low ppmm camera spaces.
        spacing = self.pixels_per_mm
        if spacing < 50:
            spacing *= 100

        annotations.draw_grid(center=self.image_center, spacing=spacing)
        annotations.draw_crosshairs(center=self.image_center)
