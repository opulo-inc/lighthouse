# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from dataclasses import dataclass, field

import pytest

from .lazy_dict import LazyDict


def test_semantics():
    lazy_dict = LazyDict[str, int]()

    # Set/get regular value
    lazy_dict["a"] = 100
    assert lazy_dict["a"] == 100

    # Set/get lazy value
    lazy_dict["b"] = lambda: 42
    assert lazy_dict["b"] == 42

    # Ensure lazy value is only computed once
    lazy_dict["c"] = SingleUseCallable(lambda: 42)
    assert lazy_dict["c"] == 42
    assert lazy_dict["c"] == 42, "should not raise when accessed again"

    # Ensure that accessing a non-existent key raises KeyError
    with pytest.raises(KeyError):
        _ = lazy_dict["non_existent"]


def test_iteration():
    source_data = {
        "a": 1,
        "b": lambda: 42,
    }

    lazy_dict = LazyDict[str, int](source_data)
    assert list(lazy_dict.keys()) == ["a", "b"]
    assert lazy_dict.data == source_data, "values should not be reified on keys()"

    lazy_dict = LazyDict[str, int](source_data)
    assert list(lazy_dict.values()) == [1, 42], "values should be reified on values()"

    lazy_dict = LazyDict[str, int](source_data)
    assert list(lazy_dict.items()) == [("a", 1), ("b", 42)], "items should reify values"


@dataclass(slots=True)
class SingleUseCallable[T]:
    """A callable that can only be called once."""

    func: Callable[[], T]
    called: bool = field(default=False, init=False)

    def __call__(self) -> T:
        if self.called:
            msg = "This callable can only be called once."
            raise RuntimeError(msg)
        self.called = True
        return self.func()
