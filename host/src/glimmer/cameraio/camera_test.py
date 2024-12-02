# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import override

import pytest

from glimmer.common.canvas2d import ImageBitmap
from glimmer.common.testing import image_diff
from glimmer.common.testing.resources import read_image

from .camera import Camera
from .errors import ControlsNotSupportedError, StreamingNotSupportedError
from .types import CameraConfig, CameraControlValues, CameraTransforms, ICameraSnapshotter


def test_constructor():
    config = CameraConfig()
    cam = Camera("test", config=config)

    assert cam.name == "test"
    assert cam.state().config == config
    assert not cam.supports_controls()
    assert not cam.state().supports_controls
    assert not cam.supports_streaming()
    assert not cam.state().supports_streaming
    assert not cam.is_streaming()
    assert not cam.state().is_streaming


def test_unsupported_controls():
    config = CameraConfig()
    cam = Camera("test", config=config)

    with pytest.raises(ControlsNotSupportedError):
        cam.list_controls()

    with pytest.raises(ControlsNotSupportedError):
        cam.set_controls(CameraControlValues())


def test_unsupported_streaming():
    config = CameraConfig()
    cam = Camera("test", config=config)

    with pytest.raises(StreamingNotSupportedError):
        cam.start_streaming()

    # shouldn't raise, should just return silently.
    cam.stop_streaming()


def test_set_transforms():
    config = CameraConfig()
    cam = Camera("test", config=config)

    assert cam.state().transforms.is_default

    cam.set_transforms(CameraTransforms(flip_vertical=True))

    assert not cam.state().transforms.is_default
    assert cam.state().transforms.flip_vertical


class StubSnapshotter(ICameraSnapshotter):
    def __init__(self, src):
        super().__init__()
        self.src = src

    @override
    def take_snapshot(self) -> bytes:
        return self.src


def test_snapshot():
    img = read_image("resources/f-100x100.webp")
    snapshotter = StubSnapshotter(img.encode("jpg"))
    config = CameraConfig()
    cam = Camera("test", config=config, snapshotter=snapshotter)

    result = cam.take_snapshot()
    result_img = ImageBitmap.load(result)

    image_diff.assert_images(img, result_img, 2)


def test_snapshot_with_transforms():
    img = read_image("resources/f-100x100.webp")
    img_flipped = read_image("resources/f-100x100-vflip.webp")
    snapshotter = StubSnapshotter(img.encode("jpg"))
    config = CameraConfig()
    cam = Camera("test", config=config, snapshotter=snapshotter)

    cam.set_transforms(CameraTransforms(flip_vertical=True))
    result = cam.take_snapshot()
    result_img = ImageBitmap.load(result)

    image_diff.assert_images(img_flipped, result_img, 2)
