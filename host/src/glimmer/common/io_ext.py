# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from os import PathLike
from pathlib import Path
from typing import Protocol, cast, runtime_checkable

# TODO: Python 3.14 introduces protocols that can replace `SupportsWrite` and `SupportsRead`.


@runtime_checkable
class SupportsWrite[T](Protocol):
    def write(self, s: T, /) -> object: ...


@runtime_checkable
class SupportsRead[T](Protocol):
    def read(self, length: int = ..., /) -> T: ...


type ReaderSource[T] = str | Path | PathLike | SupportsRead[T]


@contextmanager
def create_reader[T](source: ReaderSource[T], *, mode: str) -> Generator[SupportsRead[T]]:
    match source:
        case str() | Path():
            with Path(source).open(mode) as fh:
                yield cast(SupportsRead[T], fh)
        case SupportsRead():
            yield source
        case _:
            msg = f"Expected str, Path, or IO, got {type(source)}"
            raise TypeError(msg)


type WriterDestination[T] = str | Path | PathLike | SupportsWrite[T]


@contextmanager
def create_writer[T](destination: WriterDestination[T], *, mode: str) -> Generator[SupportsWrite[T]]:
    match destination:
        case str() | Path():
            with Path(destination).open(mode) as fh:
                yield cast(SupportsWrite[T], fh)
        case SupportsWrite():
            yield destination
        case _:
            msg = f"Expected str, Path, or IO, got {type(destination)}"
            raise TypeError(msg)


def write_text(
    destination: WriterDestination[str],
    data: str,
    *,
    mode: str = "w",
) -> None:
    """Writes text to a file or any object that supports writing text."""
    with create_writer(destination, mode=mode) as writer:
        writer.write(data)


def append_text(
    destination: WriterDestination[str],
    data: str,
    *,
    mode: str = "a",
) -> None:
    """Appends text to a file or any object that supports writing text."""
    return write_text(destination, data, mode=mode)


def write_bytes(
    destination: WriterDestination[bytes],
    data: bytes,
    *,
    mode: str = "wb",
) -> None:
    """Writes bytes to a file or any object that supports writing bytes."""
    with create_writer(destination, mode=mode) as writer:
        writer.write(data)


def append_bytes(
    destination: WriterDestination[bytes],
    data: bytes,
    *,
    mode: str = "ab",
) -> None:
    """Appends bytes to a file or any object that supports writing bytes."""
    return write_bytes(destination, data, mode=mode)
