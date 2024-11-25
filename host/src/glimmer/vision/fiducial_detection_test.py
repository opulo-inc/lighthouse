# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.testing import resources

from .fiducial_detection import detect_fiducials


def test_detect_fiducials():
    src = resources.read_image("resources/fiducial.webp")

    mmpx = 0.01302083
    ppmm = 1 / mmpx

    result = detect_fiducials(
        src,
        diameter_mm=1.0,
        ppmm=ppmm,
        margin=0.25,
    )

    assert len(result) == 1
    assert result[0].image_x == pytest.approx(src.width / 2, 1e-1)
    assert result[0].image_y == pytest.approx(src.height / 2, 1e-1)
    assert result[0].image_diameter == pytest.approx(75, 1e-1)
    assert result[0].diameter == pytest.approx(1, 1e-1)
    assert result[0].x == pytest.approx(0, 1e-1, 1e-1)
    assert result[0].y == pytest.approx(0, 1e-1, 1e-1)
