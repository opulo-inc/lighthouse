# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources
from glimmer.common.geometry.matrix3 import Matrix3

from . import homography
from .vec2 import Vec2

# Normalized square coordinates:
#  (-1, 1)     (1, 1)
#    a┌─────────┐d
#     │         │
#     │         │
#     │         │
#    b└─────────┘c
#  (-1, -1)    (1, -1)
#
NORMALIZED_Q1_SQUARE_POINTS = ((-1, 1), (-1, -1), (1, -1), (1, 1))


# Modified square coordinates:
#  (0, 100)    (100, 100)
#    a┌─────────┐d
#     │         │
#     │         │
#     │         │
#    b└─────────┘c
#  (0, 0)      (100, 0)
#
MODIFIED_Q1_SQUARE_POINTS = ((0, 100), (0, 0), (100, 0), (100, 100))

# Modified square coordinates:
#  (0, 0)      (100, 0)
#    a┌─────────┐d
#     │         │
#     │         │
#     │         │
#    b└─────────┘c
#  (0, 100)    (100, 100)
#
MODIFIED_Q4_SQUARE_POINTS = ((0, 0), (0, 100), (100, 100), (100, 0))


# Simple image space coordinates:
#         image
#  (0, 0)      (1280, 0)
#    a┌─────────┐d
#     │         │
#     │         │
#     │         │
#    b└─────────┘c
#  (0, 720)    (1280, 720)
#
IMAGE_Q4_SPACE_POINTS = ((0, 0), (0, 720), (1280, 720), (1280, 0))


def _check_matrix(src, dst, mat: Matrix3, tol: float = 1e-9):
    inv = mat.inverse()
    for world, image in zip(src, dst, strict=True):
        assert mat.map_point(world).is_close(image, tol)
        assert inv.map_point(image).is_close(world, tol)


def test_estimate_similarity_transform():
    world_points = NORMALIZED_Q1_SQUARE_POINTS
    image_points = MODIFIED_Q1_SQUARE_POINTS

    mat = homography.estimate_similarity_transform(src_points=world_points, dst_points=image_points)

    _check_matrix(world_points, image_points, mat)


def test_estimate_affine_transform():
    # estimate affine can handle the mirror/flip of Q1 -> Q4 transformation
    world_points = NORMALIZED_Q1_SQUARE_POINTS
    image_points = MODIFIED_Q4_SQUARE_POINTS

    mat = homography.estimate_affine_transform(src_points=world_points, dst_points=image_points)

    _check_matrix(world_points, image_points, mat)


def test_estimate_affine_transform_against_known_dataset():
    tomldata = resources.read_toml("v3/bottom-camera/nozzles/n045/dataset.toml")
    camera_info = tomldata["camera"]
    camera_position = camera_info["world_position"]
    image_center = camera_info["image_size"][0] / 2, camera_info["image_size"][1] / 2
    world_points = [Vec2(*entry["mm"][:2]) for entry in tomldata["images"]]
    image_points = [Vec2(*entry["px"][:2]) for entry in tomldata["images"]]

    mat = homography.estimate_affine_transform(src_points=world_points, dst_points=image_points)

    # Check that the center of the image corresponds to the camera's world position.
    assert mat.inverse().map_point(image_center).is_close(camera_position, rel=1e-2)

    _check_matrix(world_points, image_points, mat, tol=1e-2)
