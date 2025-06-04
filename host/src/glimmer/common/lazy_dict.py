# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections import UserDict
from collections.abc import Callable, Hashable, ItemsView, Mapping, ValuesView
from typing import cast, override


class LazyDict[K: Hashable, V](UserDict[K, V]):
    """A dictionary that lazily computes values when accessed.

    This is useful for cases where the computation of the value is expensive and you want to avoid doing it until
    necessary."""

    type LazyV = V | Callable[[], V]

    def __init__(self, dict: Mapping[K, LazyV] | None = None, /, **kwargs: LazyV):  # noqa: A002
        super().__init__(dict, **kwargs)  # type: ignore[call-arg]

    @override
    def __setitem__(self, key: K, item: LazyV) -> None:
        self.data[key] = cast(V, item)

    @override
    def __getitem__(self, key: K) -> V:
        value = super().__getitem__(key)

        if callable(value):
            value = cast(V, value())
            self.data[key] = value

        return value

    def lazy_get(self, key: K) -> LazyV:
        """Get the value without reifying it."""
        return self.data[key]

    def lazy_values(self) -> ValuesView[LazyV]:
        """Iterate values without reifying them."""
        return self.data.values()

    def lazy_items(self) -> ItemsView[K, LazyV]:
        """Iterate values without reifying them."""
        return self.data.items()
