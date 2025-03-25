# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from .matrix3 import Matrix3
from .spatial_transform import SpatialTransform


def test_create():
    forward = Matrix3.create_scale(2, 2)
    reverse = forward.inverse()

    transform = SpatialTransform(forward=forward)
    assert transform.forward == forward
    assert transform.reverse == reverse, "should create the reverse matrix if not specified"

    transform = SpatialTransform(reverse=reverse)
    assert transform.forward == forward
    assert transform.reverse == reverse, "should create the reverse matrix if not specified"

    inv_transform = transform.inverse()
    assert inv_transform.forward == transform.reverse
    assert inv_transform.reverse == transform.forward


def test_create_error():
    with pytest.raises(ValueError, match="forward"):
        SpatialTransform()


def test_operators():
    forward = Matrix3.create_scale(2, 2)

    t1 = SpatialTransform(forward=forward)
    t2 = SpatialTransform(forward=forward)

    assert t1 == t2
    assert hash(t1) == hash(t2)
