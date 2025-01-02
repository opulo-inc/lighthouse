# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common import resources

from .image_diff import assert_images


def test_assert_images_same_path():
    assert_images("red-circle.png", "red-circle.png")


def test_assert_images_same_mixed():
    candidate = resources.read_image("red-circle.png")
    assert_images("red-circle.png", candidate)


def test_assert_images_different():
    with pytest.raises(AssertionError):
        assert_images("red-circle.png", "blue-circle.png")
