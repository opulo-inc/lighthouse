# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Tools for describing and using camera <-> world space transformations."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol, Self, override

from glimmer.common.geometry.bbox2 import BBox2

from . import homography
from .matrix3 import Matrix3
from .spatial_transform import SpatialTransform
from .vec2 import Vec2, Vec2Like

type ImageSize = tuple[int, int]


@dataclass(slots=True, frozen=True, kw_only=True)
class CameraPose:
    """A camera's pose describes its geometric properties and provides means of transforming between world, camera,
    and image space.

    This is analogous to the model/view/projection stack seem in graphics and games, but adapted for machine-mounted
    cameras.

    - **world** space is the physical space the camera lives in.
    - **camera** space is the projection of world space onto the camera's viewport. Unlike world space,
      camera space has its origin at the center of the camera's viewport.
    - **image** space is the pixel coordinate space for images captured by the camera.

    Since there are three coordinate spaces, two sets of transformations that describe moving between them:

    - the `world` transformation goes from *world* to *camera* space.
    - the `camera` transformation goes from *camera* to *image* space.

    There's also a `world_camera` transformation that just combines the `world` and `camera` transformations as a
    convenience.

    NOTE: This model has inherit limitations intended to reduce complexity:

    - The real world is 3D and this is modeled in 2D. The 2D plane is fixed at camera's focal plane.
    - Due to lens distortion, the real transformations between camera and image space are non-linear. This is not
      accounted for here, so transforms are **less accurate** outside of the center of the image. This could be
      accounted for by using lens correction on images *before* using pose, but for our purposes we are almost always
      doing measurements in the center of the camera's viewport, so it hasn't been necessary yet.
    - The world to camera space transformation only encodes *translation*. Any rotation or skew is left in the camera
      to image transformation. So far, this hasn't been an issue but it's useful to know.
    """

    world: SpatialTransform = field(repr=False)
    """The matrices describing transformations from world to camera space."""

    camera: SpatialTransform = field(repr=False)
    """The matrices describing transformations from camera to image space (forward) and image to camera space
    (reverse).

    Where `M @ (0, 0) = (w / 2, h / 2)`, that is, the origin in camera space is in the dead center of the image.
    """

    world_camera: SpatialTransform = field(repr=False)
    """The matrices describing the complete transformations from world to image space, essentially a combination of
    `camera` and `world`."""

    position: Vec2
    """The position of the camera in world space. This is the same as the translation part of `world`."""

    image_size: ImageSize
    """The size of an image taken with the camera."""

    image_center: Vec2
    """The center of the image, `(0, 0)` in camera space cooresponds to this position in image space."""

    pixels_per_mm: float

    #
    # Creation methods
    #

    @classmethod
    def ensure_camera_pose(cls, value: HasCameraPose | CameraPose | CameraPosedValue) -> CameraPose:
        match value:
            case CameraPose():
                return value
            case _:
                return value.camera_pose

    @classmethod
    def create(cls, *, world: SpatialTransform, camera: SpatialTransform, image_size: ImageSize) -> Self:
        return cls(
            world=world,
            camera=camera,
            image_size=image_size,
            world_camera=SpatialTransform(forward=camera.forward @ world.forward),
            position=world.reverse.map_origin(),
            pixels_per_mm=camera.forward.map_radius(1),
            image_center=Vec2(image_center(image_size)),
        )

    @classmethod
    def create_passthrough(
        cls,
        *,
        image_size: ImageSize,
    ):
        """Creates a 'passthrough' pose, where *most* transformations are essentially no-ops- pixels per mm is 1, world and
        image space are the same, however, camera space still has its origin at the center of the image."""

        cx, cy = image_center(image_size)
        matrix = Matrix3.create_translation(cx, cy)

        return cls.create(
            camera=SpatialTransform(forward=matrix),
            world=SpatialTransform(forward=matrix.inverse()),
            image_size=image_size,
        )

    @classmethod
    def create_from_camera_matrix(
        cls,
        *,
        camera_matrix: Matrix3,
        position: Vec2 | None = None,
        image_size: ImageSize,
    ) -> Self:
        """Creates a camera pose from a camera matrix, image size, and optionally a position.

        The camera matrix should **not** contain any translation. Translation should be decomposed and passed in as
        `position`.
        """
        if position is None:
            position = Vec2()

        world_r = Matrix3.create_translation(position)

        return cls.create(
            camera=SpatialTransform(forward=camera_matrix),
            world=SpatialTransform(reverse=world_r),
            image_size=image_size,
        )

    @classmethod
    def create_from_known_properties(
        cls,
        *,
        image_size: ImageSize,
        position: Vec2Like | None = None,
        pixels_per_mm: float = 1,
        flip_y: bool = True,
    ) -> Self:
        """Creates a camera pose using known basic properties about the camera, specifically its image size and
        pixels / mm.

        NOTE:
        - `flip_y` is almost always necessary since machine coordinates have Y+ pointing up, whereas images have Y+
           pointing down.

        See:
        - https://docs.opencv.org/4.12.0/d9/d0c/group__calib3d.html#ga744529385e88ef7bc841cbe04b35bfbf
        """
        position = Vec2(position or (0, 0))

        cx, cy = image_center(image_size)

        world_r = Matrix3.create_translation(position)
        camera = (
            Matrix3.create_identity()
            @ Matrix3.create_translation(cx, cy)
            @ Matrix3.create_scale(pixels_per_mm, pixels_per_mm)
            @ Matrix3.create_scale(1, -1 if flip_y else 1)
        )
        return cls.create(
            camera=SpatialTransform(forward=camera),
            world=SpatialTransform(reverse=world_r),
            image_size=image_size,
        )

    @classmethod
    def create_from_corresponding_points(
        cls,
        *,
        world_points: Sequence[Vec2Like],
        image_points: Sequence[Vec2Like],
        image_size: ImageSize,
    ) -> Self:
        """Creates a camera pose by estimating the homography between a set of cooresponding world and image points
        and then decomposing the homography into separate world and image matrices.

        See also:
        - `homography.estimate_affine_transformation`
        - `homography.decompose_world_image_to_world_camera_image`
        """

        world_image = homography.estimate_affine_transform(
            src_points=world_points,
            dst_points=image_points,
        )

        world_camera, camera_image = decompose_world_image(
            world_image=world_image,
            image_size=image_size,
        )

        return cls.create(
            camera=SpatialTransform(forward=camera_image),
            world=SpatialTransform(forward=world_camera),
            image_size=image_size,
        )

    @classmethod
    def create_from_bbox2_and_image_size(
        cls,
        bb: BBox2,
        *,
        image_size: ImageSize,
        flip_y: bool = True,
    ):
        ppmm = max(image_size) / max(bb.size)
        return CameraPose.create_from_known_properties(
            position=bb.center,
            image_size=image_size,
            pixels_per_mm=ppmm,
            flip_y=flip_y,
        )

    @classmethod
    def create_from_tomldata(cls, tomldata: dict, **kwargs) -> Self:
        if "camera" in tomldata:
            tomldata = tomldata["camera"]

        if "world_position" in tomldata:
            kwargs.setdefault("position", Vec2(tomldata["world_position"]))
        if "position" in tomldata:
            kwargs.setdefault("position", Vec2(tomldata["position"]))

        kwargs.setdefault("image_size", tuple(tomldata["image_size"]))
        kwargs.setdefault("pixels_per_mm", tomldata["pixels_per_mm"])
        kwargs.setdefault("flip_y", tomldata["flip_y"])

        return cls.create_from_known_properties(**kwargs)

    #
    # Serialization
    #

    def to_tomldata(self):
        return dict(
            position=list(self.position),
            image_size=list(self.image_size),
            pixels_per_mm=self.pixels_per_mm,
            flip_y=self.is_y_flipped,
        )

    #
    # Introspection
    #

    @property
    def is_y_flipped(self) -> bool:
        return self.camera.forward.get_scale()[1] < 0

    @override
    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"position={self.position::s}, "
            f"image_size={self.image_size}, "
            f"pixels_per_mm={self.pixels_per_mm}, "
            f"flip_y={self.is_y_flipped}, "
            f"matrix={self.world_camera.forward::s}"
            f")"
        )

    #
    # Operations
    #

    def with_position(self, position: Vec2) -> Self:
        world_r = Matrix3.create_translation(position)
        world_f = world_r.inverse()
        return self.create(
            camera=self.camera,
            world=SpatialTransform(forward=world_f, reverse=world_r),
            image_size=self.image_size,
        )

    def crop_xywh(self, x: float, y: float, w: float, h: float) -> Self:
        # Create the new camera matrix by undoing the translation to the old image center and then translating to the
        # cropped image center.
        cx0, cy0 = self.image_center
        cx, cy = w / 2, h / 2
        trans0 = Matrix3.create_translation((cx0, cy0)).inverse()
        trans1 = Matrix3.create_translation((cx, cy))
        camera = trans1 @ trans0 @ self.camera.forward

        # Calculate the new world position by mapping the cropped image center in old image space to world space.
        cx1, cy1 = x + cx, y + cy  # cropped image center coordinate in uncropped image space
        # We can skip this is the crop is centered, as it'll have the exact same position.
        if (cx1, cy1) == (cx0, cy0):
            position = self.position
            world = self.world
        else:
            position = self.image_to_world((cx1, cy1))
            world_r = Matrix3.create_translation(position)
            world_f = world_r.inverse()
            world = SpatialTransform(forward=world_f, reverse=world_r)

        # NOTE: It's possible that if the world matrix encoded something other than translation, it would be lost by
        # the above process.

        world_camera = SpatialTransform(forward=camera @ world.forward)
        return self.__class__(
            world=world,
            camera=SpatialTransform(forward=camera),
            image_size=(int(w), int(h)),
            world_camera=world_camera,
            position=position,
            pixels_per_mm=self.pixels_per_mm,
            image_center=Vec2(cx, cy),
        )

    def crop_corners(self, x0: float, y0: float, x1: float, y1: float) -> Self:
        return self.crop_xywh(x0, y0, x1 - x0, y1 - y0)

    #
    # Mapping
    #

    def mm_to_px(self, mm: float) -> float:
        """Shortcut for `self.camera.forward.map_radius()`"""
        return self.camera.forward.map_radius(mm)

    def px_to_mm(self, px: float) -> float:
        """Shortcut for `self.camera.reverse.map_radius()`"""
        return self.camera.reverse.map_radius(px)

    def world_to_camera(self, v: Vec2Like) -> Vec2:
        """Maps a point from world to camera space, shortcut for `self.world.forward.map_point()`."""
        return self.world.forward.map_point(v)

    def camera_to_world(self, v: Vec2Like) -> Vec2:
        """Maps a point from camera to world space, shortcut for `self.world.reverse.map_point()`."""
        return self.world.reverse.map_point(v)

    def camera_to_image(self, v: Vec2Like) -> Vec2:
        """Maps a point from camera to image space, shortcut for `self.camera.forward.map_point()`."""
        return self.camera.forward.map_point(v)

    def image_to_camera(self, v: Vec2Like) -> Vec2:
        """Maps a point from image to camera space, shortcut for `self.camera.reverse.map_point()`."""
        return self.camera.reverse.map_point(v)

    def world_to_image(self, v: Vec2Like) -> Vec2:
        """Maps a point from world to image space, shortcut for `self.world_camera.forward.map_point()`."""
        return self.world_camera.forward.map_point(v)

    def image_to_world(self, v: Vec2Like) -> Vec2:
        """Maps a point from image to world space, shortcut for `self.world_camera.reverse.map_point()`."""
        return self.world_camera.reverse.map_point(v)


def image_center(image_size: ImageSize):
    w, h = image_size
    return w / 2, h / 2


def decompose_world_image(world_image: Matrix3, image_size: tuple[int, int]):
    """Given an estimated world -> image transformation, decomposes it into separate world -> camera and
    camera -> image transformations.

    Using the `estimate_similarity_transformation` and `estimate_affine_transformation` generally result in a
    transformation that describes moving from world space (mm) directly to image space (px). Sometimes it's useful to
    split it into two parts: the first to go from world to camera space and a second for camera to image space.

    In this case, "camera space" is in world coordinates (typically mm) and its origin (0, 0) is the *image center*,
    `M @ (0, 0) = (w / 2, h / 2)`. As such, the `world -> camera` matrix only encodes translation, all other
    properties are encoded in the `camera -> image` matrix. Combining the two decomposed matrices should produce the
    original matrix provided.
    """
    image_world = world_image.inverse()

    # The transform is offset by the camera's position in world space. This decomposes it to a position and a
    # normalized transform where the origin maps to the image center.
    # NOTE: We do not decompose rotation, scale, or skew here. That's left in the camera matrix.
    position = image_world.map_point(image_center(image_size))

    camera_world = Matrix3.create_translation(position)
    world_camera = camera_world.inverse()

    camera_image = world_image @ camera_world

    recomposed = camera_image @ world_camera

    if camera_image @ world_camera != world_image:
        err = ValueError("expected decomposed matrices to recompose")
        err.add_note(f"{world_image=!r}")
        err.add_note(f"{camera_image=!r}")
        err.add_note(f"{camera_world=!r}")
        err.add_note(f"{recomposed=!r}")
        raise err

    return world_camera, camera_image


class HasCameraPose(Protocol):
    camera_pose: CameraPose


class SupportsCameraPoseTransform(Protocol):
    def transform(self, matrix: Matrix3) -> Self: ...


@dataclass(slots=True, frozen=True)
class CameraPosedValue[T: SupportsCameraPoseTransform]:
    image: T
    camera: T
    world: T
    camera_pose: CameraPose

    @classmethod
    def create_from_image_space(cls, value: T, camera_pose: CameraPose) -> Self:
        camera_value = value.transform(camera_pose.camera.reverse)
        world_value = value.transform(camera_pose.world_camera.reverse)

        return cls(
            image=value,
            camera=camera_value,
            world=world_value,
            camera_pose=camera_pose,
        )

    @classmethod
    def create_from_camera_space(cls, value: T, camera_pose: CameraPose) -> Self:
        image_value = value.transform(camera_pose.camera.forward)
        world_value = value.transform(camera_pose.world.reverse)

        return cls(
            image=image_value,
            camera=value,
            world=world_value,
            camera_pose=camera_pose,
        )
