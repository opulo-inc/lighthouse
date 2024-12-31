# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images, resources

from .image import VisionImage
from .nozzle_detection import detect_nozzle


def load_nozzle_img():
    return VisionImage.load(resources.resolve("nozzle-045-x-241.891-y-211.564.webp"))


def test_detect_nozzle_simple():
    img = load_nozzle_img()
    x, y, r = detect_nozzle(img, create_checkpoints=True)

    assert x == pytest.approx(img.width / 2, 1e-2)
    assert y == pytest.approx(img.height / 2, 1e-2)
    assert r == pytest.approx(6, 1e-1)

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)
