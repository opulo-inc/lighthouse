# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
import re
from collections.abc import Iterable, Sequence
from typing import Literal, NamedTuple, SupportsFloat

import numpy as np


def format_scalar(number: SupportsFloat, spec: str | _SpecOptions) -> str:
    """
    Formats a number using extended formatting specs.

    Adds additional formatting type `v`, which is also the default for numbers (int, float, etc.). When using `v`, it
    uses `numpy.format_float_positional()` for better control over the presentation of floating point numbers. The
    formatting specification for `v` is similar to Python's `f` and `g` float formats:

    ```
    spec        ::= [[fill]align][sign]["0"][width]["." precision][trim][type]
    fill        ::= <any character>
    align       ::= "<" | ">" | "^"
    sign        ::= "+" | "-" | " "
    width       ::= digit+
    precision   ::= digit+
    trim        ::= "+" | "-" | "_"
    type        ::= v
    ```

    Where:

    1. Options for `fill`, `align`, `sign`, and `width` operate the same as their standard counterparts.
    2. The `precision` option is the maximum number of digits **after** the decimal point. The default is `6`.
    3. The `trim` option controls trailing digits:
        - `-` trims all trailing digits and any trailing decimal point (same as numpy's `-` option) (default)
        - `+` keeps trailing zero (same as numpy's `k` option)
        - `_` trims all but the zero before the decimal point and adds it if needed (same as numpy's `0` option)

    If the spec type is not `v` or unspecified, then the value will be formatted using Python's built-in `format()`.

    Examples:
    - `format_number(42.00001, ".3z") == "42"`
    - `format_number(42.00001, ".3-z") == "42"`
    - `format_number(42.00001, ".3+z") == "42.000"`
    - `format_number(42.00001, ".3_z") == "42.0"`

    Refs:
    - https://numpy.org/doc/stable/reference/generated/numpy.format_float_positional.html
    - https://docs.python.org/3/library/string.html#format-specification-mini-language

    """

    spec = parse_scalar_format_spec(spec)
    if isinstance(spec, str):
        # use standard number formatting.
        return format(number, spec)

    match spec.trim:
        case "_":
            trim = "0"
        case "+":
            trim = "k"
        case "-":
            trim = "-"

    formatted = np.format_float_positional(
        float(number),
        precision=spec.precision,
        unique=True,
        fractional=True,
        trim=trim,
        sign=(spec.sign != "-"),
    )

    # Special-case handling of options numpy doesn't handle for us.
    if spec.sign == " " and formatted[0] == "+":
        formatted = " " + formatted[1:]

    if spec.width != -1:
        formatted = format(formatted, f"{spec.fill}{spec.align}{spec.width}")

    return formatted


def format_scalars(numbers: Iterable[SupportsFloat], spec: str | _SpecOptions) -> Sequence[str]:
    spec = parse_scalar_format_spec(spec)
    return [format_scalar(n, spec) for n in numbers]


def parse_scalar_format_spec(spec: str | _SpecOptions) -> str | _SpecOptions:
    if not spec or isinstance(spec, _SpecOptions):
        return spec

    # Is this not one of our special formatting strings?
    if spec[-1] in _STANDARD_TYPES:
        return spec

    return _parse_number_format_spec(spec)


# NOTE: Separate function for the time consuming parts to optimize the use of lru_cache. Without this, trivial cases
# like a non-special format spec would eat the cache space.
@functools.lru_cache
def _parse_number_format_spec(spec: str) -> _SpecOptions:
    match = _FORMAT_SPEC_EXPR.match(spec)

    if not match:
        msg = f"invalid format specifier {spec}"
        raise ValueError(msg)

    kw = {k: v for k, v in match.groupdict().items() if v is not None}

    for k in ("precision", "width"):
        if k in kw:
            kw[k] = int(kw[k])

    # kw.pop("type", None)

    return _DEFAULT_SPEC_OPTIONS._replace(**kw)


_STANDARD_TYPES = {"b", "c", "d", "e", "E", "f", "F", "g", "G", "n", "o", "s", "x", "X", "%"}
_FORMAT_SPEC_EXPR = re.compile(
    r"^((?P<fill>.)?(?P<align>[\<\>\^]))?(?P<sign>[\+\-\ ])?0?(?P<width>\d+)?(\.(?P<precision>\d+))?(?P<trim>[\-\+\_])?(?P<type>[a-z])?$",
    re.IGNORECASE,
)


class _SpecOptions(NamedTuple):
    fill: str = " "
    align: Literal["<", ">", "^"] = ">"
    width: int = -1
    sign: Literal["+", "-", " "] = "-"
    precision: int = 6
    trim: Literal["+", "-", "_"] = "-"
    type: str = "v"


_DEFAULT_SPEC_OPTIONS = _SpecOptions()
