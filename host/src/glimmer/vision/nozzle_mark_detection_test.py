# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pytest

from glimmer.common.testing import assert_images

from ._test_helpers import create_top_camera_transform, load_nozzle_mark_img
from .nozzle_mark_detection import detect_nozzle_marks


def test_detect_nozzle_mark_simple():
    img = load_nozzle_mark_img()
    camera = create_top_camera_transform(img)

    marks = detect_nozzle_marks(
        img=img,
        camera_transform=camera,
        diameter_mm=1.2,
        create_checkpoints=True,
    )

    assert len(marks) == 1

    x, y, r = marks[0].image
    assert x == pytest.approx(img.width / 2, 1e-2)
    assert y == pytest.approx(img.height / 2, 1e-2)
    assert r == pytest.approx(90 / 2, 1e-1)

    assert img.checkpoints[-1].annotated is not None
    assert_images("auto", img.checkpoints[-1].annotated)
