# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import Final, Protocol, overload, override

from glimmer.common import io_ext

from .errors import DoesNotExistError


class IReader[T](Protocol):
    def get(self) -> T:
        """Get a singleton instance from the datastore.

        Raises:
        - `NotFoundError` if the instance is not found and no default is provided.
        """
        ...

    @overload
    def get_or(self, *, default: T) -> T: ...
    @overload
    def get_or(self, default: None = None) -> T | None: ...

    def get_or(self, default: T | None = None) -> T | None:
        """Convenience method for getting a singleton instance with a default value."""
        try:
            return self.get()
        except DoesNotExistError:
            return default


class IWriter[T](IReader[T], Protocol):
    def save(self, value: T) -> T:
        """Saves the given instance to the store."""
        ...


@dataclass(repr=False, slots=True)
class MemoryStore[T](IWriter[T]):
    initial_value: InitVar[T | None] = field(default=None)
    _value: T | None = field(default=None, init=False)

    def __post_init__(self, initial_value: T | None):
        self._value = initial_value

    @override
    def get(self) -> T:
        match self._value:
            case None:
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
