# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from ._internal import D
from .vec3d import Vec3D

TWO_PLACES = D("1.00")


# Note: there's not that many tests for Vec3D since it has limited functionality and all of it is provided by
# VecBase.


def test_basics():
    v = Vec3D(1, 2, 3)
    assert v.x == 1
    assert v.y == 2
    assert v.z == 3

    assert len(v) == 3
    assert list(v) == [1, 2, 3]
