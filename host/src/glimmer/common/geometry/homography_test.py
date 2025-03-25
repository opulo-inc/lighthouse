# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import resources

from .homography import estimate_affine_2d
from .vec2d import Vec2D


def test_estimate_affine_2d():
    # Visual representation of the coordinate spaces:
    #        world                      image
    #  (-1, 1)     (1, 1)        (0, 0)      (1280, 0)
    #     ┌─────────┐               ┌─────────┐
    #     │         │               │         │
    #     │         │               │         │
    #     │         │               │         │
    #     └─────────┘               └─────────┘
    #  (-1, -1)    (1, -1)       (0, 720)    (1280, 720)
    #
    world_points = [Vec2D(-1, 1), Vec2D(-1, -1), Vec2D(1, -1), Vec2D(1, 1)]
    image_points = [Vec2D(0, 0), Vec2D(0, 720), Vec2D(1280, 720), Vec2D(1280, 0)]

    mat = estimate_affine_2d(src_points=world_points, dst_points=image_points)
    mat_inv = mat.inverse()

    for world, image in zip(world_points, image_points, strict=True):
        assert mat @ world == image
        assert mat_inv @ image == world


def test_estimate_affine_2d_from_known_dataset():
    tomldata = resources.read_toml("v3/bottom-camera/nozzles/n045/dataset.toml")
    camera_info = tomldata["camera"]
    camera_position = camera_info["world_position"]
    image_center = camera_info["image_size"][0] / 2, camera_info["image_size"][1] / 2
    world_points = [Vec2D(*entry["mm"][:2]) for entry in tomldata["images"]]
    image_points = [Vec2D(*entry["px"][:2]) for entry in tomldata["images"]]

    mat = estimate_affine_2d(src_points=world_points, dst_points=image_points)
    mat_inv = mat.inverse()

    # Check that the center of the image corresponds to the camera's world position.
    assert mat_inv.map_point(image_center).is_close(camera_position, rel=1e-2)

    # Check transforming between image and world space.
    for world, image in zip(world_points, image_points, strict=True):
        assert mat.map_point(world).is_close(image, rel=1e-02)
        assert mat_inv.map_point(image).is_close(world, rel=1e-02)
