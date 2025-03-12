# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Sequence
from typing import assert_type, cast

from glimmer.common.itertools_ext import (
    extract_axes,
    first,
    first_or,
    interleave,
    intersperse_even,
    intersperse_odd,
    transpose,
)


def test_first():
    assert first([1, 2, 3]) == 1
    assert first_or([], "default") == "default"


def test_transpose():
    assert list(transpose([[1, 2, 3], [4, 5, 6]])) == [(1, 4), (2, 5), (3, 6)]


def test_interleave():
    assert list(interleave([1, 2, 3], [4, 5], [6, 7, 8])) == [1, 4, 6, 2, 5, 7]


def test_intersperse_even():
    assert list(intersperse_even([1, 2, 3, 4, 5], "!")) == [1, "!", 2, "!", 3, "!", 4, "!", 5, "!"]


def test_intersperse_odd():
    assert list(intersperse_odd([1, 2, 3, 4, 5], "!")) == ["!", 1, "!", 2, "!", 3, "!", 4, "!", 5]


def test_extract_axes():
    assert extract_axes([("a", 1), ("b", 2), ("c", 3), ("a", 2), ("b", 1), ("c", 2)]) == (("a", "b", "c"), (1, 2, 3))
    assert extract_axes([(1, 2, 3), (4, 5, 6), (7, 8, 9)]) == ((1, 4, 7), (2, 5, 8), (3, 6, 9))


def test_extract_axes_types():
    # Pyright is a little too smart and will treat these as Tuple[Literal[...]], so using cast forces it to use the
    # more general type.
    k0 = cast(tuple[int, str], (1, "2"))
    k1 = cast(tuple[int, str], (3, "4"))
    r = extract_axes([k0, k1])
    assert_type(r, tuple[Sequence[int], Sequence[str]])
