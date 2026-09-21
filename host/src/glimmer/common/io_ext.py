# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from os import PathLike
from pathlib import Path
from typing import Protocol, cast, runtime_checkable

# NOTE: While Python 3.14 introduces `io.Reader` and `io.Writer`, they are not proper `Protocol`s and don't support
# runtime checking.


@runtime_checkable
class Writer[T](Protocol):
    def write(self, data: T, /) -> int: ...


@runtime_checkable
class Reader[T](Protocol):
    def read(self, size: int = ..., /) -> T: ...


type ReaderSource[T] = str | Path | PathLike | Reader[T]


@contextmanager
def create_reader[T](source: ReaderSource[T], *, mode: str) -> Generator[Reader[T]]:
    match source:
        case str() | Path():
            with Path(source).open(mode) as fh:
                yield cast(Reader[T], fh)
        case Reader():
            yield source
        case _:
            msg = f"Expected str, Path, or IO, got {type(source)}"
            raise TypeError(msg)


type WriterDestination[T] = str | Path | PathLike | Writer[T]


@contextmanager
def create_writer[T](destination: WriterDestination[T], *, mode: str) -> Generator[Writer[T]]:
    match destination:
        case str() | Path():
            with Path(destination).open(mode) as fh:
                yield cast(Writer[T], fh)
        case Writer():
            yield destination
        case _:
            msg = f"Expected str, Path, or IO, got {type(destination)}"
            raise TypeError(msg)


def friendly_name(value: Reader | Writer | ReaderSource | WriterDestination) -> str:
    match value:
        case str() | Path():
            return str(value)
        case _ if (name := getattr(value, "name", None)) is not None:
            return name
        case _:
            return f"{value!s}"
