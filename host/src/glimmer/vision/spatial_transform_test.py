# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.geometry import Matrix3

from .spatial_transform import SpatialTransform


def test_spatial_transform():
    forward = Matrix3.create_scale(2, 2)
    reverse = forward.inverse()

    transform = SpatialTransform.create(
        forward=forward,
    )

    assert transform.forward == forward
    assert transform.reverse == reverse, "should create the reverse matrix if not specified"
    assert transform.name == "unnamed"

    inv_transform = transform.inverse()
    assert inv_transform.forward == transform.reverse
    assert inv_transform.reverse == transform.forward
    assert inv_transform.name == "inverse of unnamed"
