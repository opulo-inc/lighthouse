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

import itertools
import operator
from collections.abc import Callable, Generator, Iterable, Iterator, Mapping, Sequence
from typing import Any, overload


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


def interleave[T](*iterables: Iterable[T], strict: bool = False) -> Iterator[T]:
    """Return a new iterable yielding from each iterable in turn, until the shortest is exhausted.

    ```
    >>> list(interleave([1, 2, 3], [4, 5], [6, 7, 8]))
    [1, 4, 6, 2, 5, 7]
    ```
    """
    return itertools.chain.from_iterable(zip(*iterables, strict=strict))


def intersperse_even(iterable, e):
    """Creates an iterator that yields a filler element for every _even_ index.
    ```
    >>> list(intersperse_even([1, 2, 3, 4, 5], '!'))
    [1, '!', 2, '!', 3, '!', 4, '!', 5, '!']
    """
    return interleave(iterable, itertools.repeat(e), strict=False)


def intersperse_odd(iterable, e):
    """Creates an iterator that yields a filler element for every _odd_ index.
    ```
    >>> list(intersperse_even([1, 2, 3, 4, 5], '!'))
    ['!', 1, '!', 2, '!', 3, '!', 4, '!', 5]
    """
    return interleave(itertools.repeat(e), iterable, strict=False)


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


type IterableOrMappingTo[T] = Mapping[Any, T] | Iterable[T]


def iterate_values[T](iterable: IterableOrMappingTo[T]) -> Generator[T]:
    """If given a mapping, yields its values. If given any other iterable, yields its elements."""
    if isinstance(iterable, Mapping):
        yield from iterable.values()
    else:
        yield from iterable


def unique_justseen[T](iterable: Iterable[T], key: Callable[[T], Any] | None = None) -> Iterable[T]:
    """Yield unique elements, preserving order. Remember only the last seen element."""
    if key is None:
        return map(operator.itemgetter(0), itertools.groupby(iterable))

    return map(next, map(operator.itemgetter(1), itertools.groupby(iterable, key)))
