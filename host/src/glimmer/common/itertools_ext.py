# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Additional iteration tools.

Some of these are basic shortcuts, some are based on itertools recipes, some are based on moreitertools.

Refs:
- https://docs.python.org/3/library/itertools.html#module-itertools
- https://more-itertools.readthedocs.io/
- https://github.com/more-itertools/more-itertools/blob/master/more_itertools/recipes.pyi
"""

from collections.abc import Iterable, Iterator, Sequence
from typing import overload


def first[T](iterable: Iterable[T]) -> T:
    for item in iterable:
        return item
    msg = "first() called on empty iterable"
    raise ValueError(msg)


def first_or[T](iterable: Iterable[T], default: T) -> T:
    for item in iterable:
        return item
    return default


def transpose[T](matrix: Iterable[Iterable[T]]) -> Iterator[tuple[T, ...]]:
    """Transpose a matrix or "unzip" a list of tuples."""
    return zip(*matrix, strict=True)


@overload
def extract_axes[T0, T1](keys: Iterable[tuple[T0, T1]]) -> tuple[Sequence[T0], Sequence[T1]]: ...
@overload
def extract_axes[T](keys: Iterable[tuple[T, ...]]) -> tuple[Sequence[T], ...]: ...
def extract_axes[T](keys: Iterable[Iterable[T]]) -> Iterable[Sequence[T]]:
    """Given a list of `[(row, column), ...]` coordinate pairs, returns `([row, ...], [column, ...])`.

    That is, it returns a separate list for all rows and all columns. For example, given:

    ```python
    [("a", 1), ("b", 2), ("c", 3), ("a", 2), ("b", 1), ("c", 2)]
    ```

    returns

    ```python
    (["a", "b", "c"], [1, 2, 3])
    ```

    Columns and rows are unique and order is preserved- rows and columns are ordered by when they occur in the input.

    This also works on higher-dimensional coordinate tuples.
    """
    # A little explanation for future explorers:
    # - zip(*keys) when used on something like `[(a, 1), (b, 2), (c, 3)]` transposes it to `[(a, b, c), (1, 2, 3)]`.
    # - list(dict.fromkeys(v)) is almost the same as `set(v)` *except* `set()` does not preserve order while `dict.fromkeys` does.
    return tuple(tuple(dict.fromkeys(v)) for v in zip(*keys, strict=True))
