# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.math.matrix3 import Matrix3
from glimmer.common.testing import resources
from glimmer.common.testing.image_diff import assert_images

from .default import ImageBitmap
from .helpers import ImageTransforms, transform_image


class TestTransformImage:
    def _make_image(self):
        return ImageBitmap.load(resources.path("resources/f-100x100.webp"))

    def _transform_and_check(self, m: Matrix3 | ImageTransforms, ref: str, tolerance: float = 100):
        img = self._make_image()
        result = transform_image(img, m)
        assert_images(ref, result, tolerance)

    def test_identity(self):
        self._transform_and_check(
            Matrix3.identity(),
            "resources/f-100x100.webp",
        )

    @pytest.mark.parametrize(
        ("degrees", "ref"),
        [
            (0, "resources/f-100x100.webp"),
            (90, "resources/f-100x100-r90.webp"),
            (180, "resources/f-100x100-r180.webp"),
            (270, "resources/f-100x100-r270.webp"),
        ],
    )
    def test_rotation(self, degrees: float, ref: str):
        tx = ImageTransforms(rotate=degrees)
        self._transform_and_check(tx, ref)

    def test_flip(self):
        tx = ImageTransforms(flip_horizontal=True)
        self._transform_and_check(tx, "resources/f-100x100-hflip.webp")
        tx = ImageTransforms(flip_vertical=True)
        self._transform_and_check(tx, "resources/f-100x100-vflip.webp")
        tx = ImageTransforms(flip_horizontal=True, flip_vertical=True)
        self._transform_and_check(tx, "resources/f-100x100-hvflip.webp")

    def test_scale(self):
        tx = ImageTransforms(scale_x=0.5, scale_y=0.5)
        self._transform_and_check(tx, "resources/f-100x100-s50.webp", tolerance=500)

    def test_transforms_order(self):
        tx = ImageTransforms(flip_horizontal=True, scale_x=1.5, scale_y=1.5, rotate=90, translate_x=10)
        self._transform_and_check(tx, "resources/f-100x100-hflip-s150-r90-tx10.webp", tolerance=1500)
