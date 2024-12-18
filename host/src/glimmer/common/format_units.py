# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for formatting units in a human friendly way.

These are intentionally pretty simplistic. For more complex unit formatting and
handling, we should switch to [pint](https://pint.readthedocs.io/en/stable/index.html)"""

import functools
from decimal import Decimal
from typing import override

import numpy as np

type Quantity = int | float | Decimal | np.floating


def _parse_format_spec(spec: str):
    # ["." precision][" " spacing]["s" | "l"]
    precision, spacing, full = (0, False, False)

    if spec.startswith("."):
        spec = spec[1:]
        if spec:
            precision = int(spec[:1])
            spec = spec[1:]

    if spec and spec[0] == " ":
        spacing = True
        spec = spec[1:]

    if spec and spec[0] == "l":
        full = True
        spacing = True

    return (precision, spacing, full)


class _Unit:
    __slots__ = ["decades", "name", "symbol"]

    def __init__(self, name: str, symbol: str, decades):
        super().__init__()
        self.name = name
        self.symbol = symbol
        self.decades = decades

    def format(self, value: Quantity, *, precision: int, spacing: bool, full: bool):
        space = " " if spacing else ""
        prefix = ""
        unit = self.name if full else self.symbol

        for decade, prefix_name, prefix_symbol, replace in self.decades:
            if abs(value) >= decade:
                value = value / decade
                prefix = prefix_name if full else prefix_symbol
                unit = "" if replace else unit
                break

        return f"{value:.{precision}f}{space}{prefix}{unit}"


class _Quantity:
    __slots__ = ["unit", "value"]

    def __init__(self, unit: _Unit, value: Quantity, *, shift: float = 1):
        super().__init__()
        self.unit = unit
        self.value: float = float(value) * shift

    @override
    def __format__(self, spec: str) -> str:
        precision, spacing, full = _parse_format_spec(spec)
        return self.unit.format(self.value, precision=precision, spacing=spacing, full=full)

    @override
    def __str__(self):
        return self.__format__("")

    @override
    def __repr__(self):
        return self.__format__("")


_PICO = (10**-12, "pico", "p", False)
_NANO = (10**-9, "nano", "n", False)
_MICRO = (10**-6, "micro", "μ", False)
_MILLI = (10**-3, "milli", "m", False)
_ONE = (1, "", "", False)
_KILO = (10**3, "kilo", "k", False)
_MEGA = (10**6, "mega", "M", False)
_GIGA = (10**9, "giga", "G", False)
_TERA = (10**12, "tera", "T", False)
_PETA = (10**15, "peta", "P", False)
_SI_DECADES = [
    _PETA,
    _TERA,
    _GIGA,
    _MEGA,
    _KILO,
    _ONE,
    _MILLI,
    _MICRO,
    _NANO,
    _PICO,
]

_METERS = _Unit("meters", "m", decades=_SI_DECADES)
_GRAMS = _Unit("grams", "g", decades=_SI_DECADES)
_DEG_C = _Unit("degrees Celsius", "°C", decades=_SI_DECADES)
_HERTZ = _Unit("hertz", "Hz", decades=_SI_DECADES)
_VOLTS = _Unit("volts", "V", decades=_SI_DECADES)
_WATTS = _Unit("watts", "W", decades=_SI_DECADES)
_OHMS = _Unit("ohms", "Ω", decades=_SI_DECADES)
_AMPS = _Unit("amps", "A", decades=_SI_DECADES)
_FARADS = _Unit("farads", "F", decades=_SI_DECADES)
_HENRY = _Unit("henry", "H", decades=_SI_DECADES)
_PASCAL = _Unit("pascals", "Pa", decades=_SI_DECADES)
_SECONDS = _Unit(
    "seconds",
    "s",
    [
        (60 * 60 * 24, "days", "d", True),
        (60 * 60, "hours", "h", True),
        (60, "minutes", "m", True),
        _ONE,
        _MILLI,
        _MICRO,
        _NANO,
        _PICO,
    ],
)


m = meter = meters = functools.partial(_Quantity, _METERS)
mm = millimeter = millimeters = functools.partial(_Quantity, _METERS, shift=10**-3)
g = gram = grams = functools.partial(_Quantity, _GRAMS)
c = degrees_c = functools.partial(_Quantity, _DEG_C)
Hz = hertz = functools.partial(_Quantity, _HERTZ)
V = Volt = Volts = volts = volt = functools.partial(_Quantity, _VOLTS)
W = Watt = Watts = watts = watt = functools.partial(_Quantity, _WATTS)
Ohms = Ohm = ohms = ohm = functools.partial(_Quantity, _OHMS)
A = Amps = Amp = amps = amp = functools.partial(_Quantity, _AMPS)
F = Farads = Farad = farads = farad = functools.partial(_Quantity, _FARADS)
H = Henry = henry = functools.partial(_Quantity, _HENRY)
Pa = Pascals = Pascal = pascals = pascal = functools.partial(_Quantity, _PASCAL)
s = seconds = second = functools.partial(_Quantity, _SECONDS)
