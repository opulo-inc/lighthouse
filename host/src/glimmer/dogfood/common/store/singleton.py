# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import Final, Protocol, override

from glimmer.common import io_ext

from .errors import DoesNotExistError


class IReader[T](Protocol):
    def get(self) -> T:
        """Get a singleton instance from the datastore.

        Raises:
        - `NotFoundError` if the instance is not found and no default is provided.
        """
        ...


class IWriter[T](IReader[T], Protocol):
    def save(self, value: T) -> T:
        """Saves the given instance to the store."""
        ...


class _MissingType:
    pass


class IStore[T](IWriter[T], Protocol): ...


_MISSING = _MissingType()


@dataclass(repr=False, slots=True)
class MemoryStore[T](IWriter[T]):
    initial_value: InitVar[T | _MissingType] = field(default=_MISSING)
    _value: T | _MissingType = field(init=False)

    def __post_init__(self, initial_value: T | _MissingType):
        self._value = initial_value

    @override
    def get(self) -> T:
        match self._value:
            case _MissingType():
                raise DoesNotExistError()
            case value:
                return value

    @override
    def save(self, value: T) -> T:
        self._value = value
        return value


class EncodeTo[T](Protocol):
    def __call__(self, value: T, dest: io_ext.WriterDestination): ...


class DecodeFrom[T](Protocol):
    def __call__(self, source: io_ext.ReaderSource) -> T: ...


@dataclass(repr=False, kw_only=True, slots=True)
class FileStore[T](IWriter[T]):
    path: Path
    encode_to: Final[EncodeTo]
    decode_from: Final[DecodeFrom]

    @override
    def get(self):
        if not self.path.exists():
            msg = f"File '{self.path!s}' does not exist"
            raise DoesNotExistError(msg)

        with self.path.open("r") as src:
            return self.decode_from(src)

    @override
    def save(self, value: T) -> T:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w") as dst:
            self.encode_to(value, dst)
        return value


@dataclass(repr=False, kw_only=True, slots=True, frozen=True)
class ChildReader[A, B](IReader[B]):
    parent: IReader[A]
    to_child: Final[Callable[[A], B]]

    @override
    def get(self) -> B:
        return self.to_child(self.parent.get())


@dataclass(repr=False, kw_only=True, slots=True, frozen=True)
class ChildWriter[A, B](ChildReader[A, B], IWriter[B]):
    parent: IWriter[A]
    to_parent: Final[Callable[[A, B], A]]

    @override
    def save(self, value: B) -> B:
        parent = self.parent.get()
        parent = self.to_parent(parent, value)
        parent = self.parent.save(parent)
        return self.to_child(parent)
