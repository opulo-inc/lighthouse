# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from ._vecbase import VecBase


class Vec3D(VecBase[3]):
    @property
    def x(self) -> Decimal:
        return self[0]

    @property
    def y(self) -> Decimal:
        return self[1]

    @property
    def z(self) -> Decimal:
        return self[2]
