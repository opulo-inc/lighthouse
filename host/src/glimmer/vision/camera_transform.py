# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Tools for describing and using camera <-> world space transformations."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cached_property
from typing import Protocol, Self, SupportsFloat, overload, override, runtime_checkable

import cv2
import numpy as np
import pydantic

from glimmer.common.math import Matrix3, Vec2D
from glimmer.vision.annotation import Annotator, SupportsAnnotate

type ImageSize = tuple[int, int]
_720P: ImageSize = (1280, 720)


type TransformableValue = SupportsFloat | Vec2D | SupportsCameraTransformation


class CameraTransform(pydantic.BaseModel):
    """Handles transforming between image and world space.

    - **image space** means pixels coordinates within an image. `(0, 0)` is the **top left** corner and `(w, h)` is
      the bottom right. Y increases as you move _downwards_.
    - **world space** means *millimeters* and has generally has `(0, 0)` as the **bottom left** corner and `(w, h)` as
      the top right. Y increases as you move _upwards_.

    Refs:
    - https://en.wikipedia.org/wiki/Camera_matrix
    - https://en.wikipedia.org/wiki/Camera_resectioning
    - https://scikit-image.org/docs/stable/api/skimage.transform.html
    """

    matrix: Matrix3
    """This is the _normalized camera matrix_ which transforms world to image space."""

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
        pixels_per_mm: float = 1,
        flip_y: bool = True,
        world_location: Vec2D | None = None,
    ) -> Self:
        """Creates a camera space using known basic properties about the camera, specifically its image size and
        pixels / mm.

        `flip_y` is almost always necessary since machine coordinates have Y+ pointing up, whereas images have Y+
        pointing down.

        `world_location` should be used with care. By default, world space coordinates are expressed **relative** to the
        camera's center. For example, a 1280x720 camera would return `(0, 0) mm` for `(640, 380) px`. This is the
        most common case for Glimmer, since we're generally trying to measure something in the center of the camera's
        field of view. On the other hand, specifying `world_location` has the effect of *translating* world space to be
        **absolute**. For example, specifying a world location of `(100, 100) mm` would cause `(640, 380) px` to
        become `(100, 100) mm`.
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

    @classmethod
    def create_from_corresponding_points(
        cls,
        *,
        world_points: Sequence[Vec2D],
        image_points: Sequence[Vec2D],
        image_size: ImageSize = _720P,
    ):
        """Creates a camera space by estimating affine transform between two sets of points."""
        matrix = lowlevel_estimate_affine_2d(world_points=world_points, image_points=image_points)
        return cls(matrix=matrix, image_size=image_size)

    def create_centered(self) -> Self:
        """Returns a copy of this camera transform with any world location offset removed, essentially putting `(0, 0)`
        in world space at `(w / 2, h / 2)` in image space.
        """
        matrix = self.matrix @ Matrix3.translation(*self.world_location.scale(-1)).inverse()
        return self.__class__(matrix=matrix, image_size=self.image_size)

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
        return self.to_world(self.image_center)

    @pydantic.computed_field
    @property
    def flip_y(self) -> bool:
        return bool(self.matrix[4] < 0)

    @overload
    def to_world(self, value: SupportsFloat) -> float: ...
    @overload
    def to_world(self, value: Vec2D) -> Vec2D: ...
    @overload
    def to_world(self, value: SupportsCameraTransformation) -> HomologousValues: ...
    def to_world(self, value: TransformableValue):
        """Transform a value from from image space to world space (px -> mm).

        For `float`s and `Vec2D`s, it returns the transformed value directly.
        For `SupportsCameraSpaceTransforms`, it transforms the value and wraps it in `CameraSpaceValues`.
        """
        match value:
            case SupportsCameraTransformation():
                world = value.__to_world_space__(self)
                return HomologousValues(image=value, world=world, camera_transform=self)
            case Vec2D():
                return self.matrix_inverse @ value
            case SupportsFloat():
                return float(value) / self.pixels_per_mm

    @overload
    def all_to_world(self, values: Iterable[SupportsFloat]) -> Sequence[float]: ...
    @overload
    def all_to_world(self, values: Iterable[Vec2D]) -> Sequence[Vec2D]: ...
    @overload
    def all_to_world(self, values: Iterable[SupportsCameraTransformation]) -> Sequence[HomologousValues]: ...
    # NOTE:I couldn't figure out how to get pyright to like this, so it's ignored for now.
    def all_to_world(self, values):  # pyright: ignore[reportInconsistentOverload]
        return [self.to_world(x) for x in values]

    @overload
    def to_image(self, value: SupportsFloat) -> float: ...
    @overload
    def to_image(self, value: Vec2D) -> Vec2D: ...
    @overload
    def to_image(self, value: SupportsCameraTransformation) -> HomologousValues: ...
    def to_image(self, value: SupportsFloat | Vec2D | SupportsCameraTransformation):
        """Transform a value from from world space to image space (mm -> px).

        For `float`s and `Vec2D`s, it returns the transformed value directly.
        For `SupportsCameraSpaceTransforms`, it transforms the value and wraps it in `CameraSpaceValues`.
        """
        match value:
            case SupportsCameraTransformation():
                image = value.__to_image_space__(self)
                return HomologousValues(image=image, world=value, camera_transform=self)
            case Vec2D():
                return self.matrix @ value
            case SupportsFloat():
                return float(value) * self.pixels_per_mm

    @overload
    def all_to_image(self, values: Iterable[SupportsFloat]) -> Sequence[float]: ...
    @overload
    def all_to_image(self, values: Iterable[Vec2D]) -> Sequence[Vec2D]: ...
    @overload
    def all_to_image(self, values: Iterable[SupportsCameraTransformation]) -> Sequence[HomologousValues]: ...
    def all_to_image(self, values):  # pyright: ignore[reportInconsistentOverload]
        return [self.to_image(x) for x in values]

    to_mm = to_world
    all_to_mm = all_to_world
    to_px = to_image
    all_to_px = all_to_image

    def __annotate__(self, annotations: Annotator, **kwargs):
        # Avoid having the grid be far too dense for low pixels/mm camera spaces
        spacing = self.pixels_per_mm
        if spacing < 50:
            spacing *= 100

        annotations.draw_grid(center=self.image_center, spacing=spacing)
        annotations.draw_crosshairs(center=self.image_center)


@runtime_checkable
class SupportsCameraTransformation(Protocol):
    """A class that can be transformed between image and camera space."""

    def __to_world_space__(self, camera_transform: CameraTransform) -> Self: ...
    def __to_image_space__(self, camera_transform: CameraTransform) -> Self: ...


@dataclass
class HomologousValues[T](SupportsAnnotate):
    """A wrapper that holds both the image space and world space versions of a value."""

    image: T
    world: T
    camera_transform: CameraTransform

    @override
    def __annotate__(self, *args, **kwargs):
        if not isinstance(self.image, SupportsAnnotate):
            msg = "{self.image!r} does not support __annotate__()"
            raise TypeError(msg)

        return self.image.__annotate__(*args, homologous_values=self, **kwargs)


def lowlevel_estimate_affine_2d(
    world_points: Sequence[Vec2D],
    image_points: Sequence[Vec2D],
) -> Matrix3:
    """Estimates an affine transformation matrix between two sets of points.

    Refs:
    - https://docs.opencv.org/3.4/d9/d0c/group__calib3d.html#ga27865b1d26bac9ce91efaee83e94d4dd
    - https://scikit-image.org/docs/stable/api/skimage.transform.html#skimage.transform.estimate_transform
    """

    from_points = np.array(world_points, dtype=np.float64)
    to_points = np.array(image_points, dtype=np.float64)

    result, _ = cv2.estimateAffine2D(
        from_=from_points,
        to=to_points,
        method=cv2.RANSAC,
        maxIters=2000,
        confidence=0.99,
        refineIters=10,
    )

    return Matrix3(*result.astype(np.float64).flatten())
