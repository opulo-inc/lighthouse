# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import decimal
from decimal import Decimal
from math import pi, tau

PI = Decimal(pi)
TAU = Decimal(tau)
POS_INF = Decimal("+Infinity")
NEG_INF = Decimal("-Infinity")

type DecimalLike = Decimal | int | float | str


def D(value: DecimalLike) -> Decimal:  # noqa: N802
    return decimal.getcontext().create_decimal(value)
