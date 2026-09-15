# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Hashable, Iterable, MutableMapping
from dataclasses import dataclass, field
from typing import Protocol, overload, override

from .errors import DoesNotExistError


class IReader[T, I: Hashable = str](Protocol):
    def list(self) -> Iterable[T]: ...

    def list_ids(self) -> Iterable[I]: ...

    def get(self, id: I) -> T:
        """
        Raises:
        - `NotFoundError` if the item is not found and no default is provided.
        """
        ...

    @overload
    def get_or(self, id: I, *, default: T) -> T: ...
    @overload
    def get_or(self, id: I, default: None = None) -> T | None: ...

    def get_or(self, id: I, default: T | None = None) -> T | None:
        try:
            return self.get(id)
        except DoesNotExistError:
            return default


class IWriter[T, I: Hashable = str](Protocol):
    def save(self, id: I, value: T) -> T:
        """Saves the given item to the store."""
        ...

    def delete(self, id: I) -> None: ...


class IStore[T, I: Hashable = str](IReader[T, I], IWriter[T, I], Protocol):
    pass


@dataclass(repr=False, kw_only=True, slots=True)
class MemoryStore[T, I: Hashable = str](IStore[T, I]):
    _items: MutableMapping[I, T] = field(default_factory=dict)

    @override
    def list(self) -> Iterable[T]:
        return self._items.values()

    @override
    def list_ids(self) -> Iterable[I]:
        return self._items.keys()

    @override
    def get(self, id) -> T:
        try:
            return self._items[id]
        except KeyError as err:
            msg = f"Item with id {id!r} not found in store"
            raise DoesNotExistError(msg) from err

    @override
    def save(self, id, value) -> T:
        self._items[id] = value
        return value

    @override
    def delete(self, id) -> None:
        self._items.pop(id, None)
