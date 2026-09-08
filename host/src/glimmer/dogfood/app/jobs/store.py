# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol, override

from glimmer.common import logging, pathlib_ext
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.common.datastore.errors import DoesNotExistError


class IStore(Protocol):
    @contextmanager
    def reader(self) -> Generator[IReader]: ...

    @contextmanager
    def writer(self) -> Generator[IWriter]: ...


class IReader(Protocol):
    def list(self) -> list[str]: ...
    def get(self, name: str) -> jobpkg.Job: ...


class IWriter(IReader, Protocol):
    def save(self, value: jobpkg.Job): ...
    def delete(self, name: str | jobpkg.Job): ...


@dataclass(kw_only=True)
class Store(IStore):
    root: Final[Path]

    _lock: Final[threading.RLock] = field(default_factory=threading.RLock, init=False)

    _log: logging.Logger = field(
        init=False,
        repr=False,
        default_factory=lambda: logging.named("jobs.store"),
    )

    @contextmanager
    def reader(self) -> Generator[IReader]:
        yield _Reader(store=self)

    @contextmanager
    def writer(self) -> Generator[IWriter]:
        with self._lock:
            yield _Writer(store=self)

    def path_to(self, name: str) -> Path:
        return pathlib_ext.safe_join(self.root, name).with_suffix(".toml")


@dataclass(kw_only=True)
class _Reader(IReader):
    store: Final[Store]

    @override
    def list(self):
        return [p.stem for p in self.store.root.glob("*.toml")]

    @override
    def get(self, name):
        path = self.store.path_to(name)

        if not path.exists():
            msg = f"job '{name}' does not exist, expected at '{path!s}'"
            raise DoesNotExistError(msg)

        with path.open("r") as src:
            job = jobpkg.toml.decoder.decode_from(src)
            job.name = name
            return job


@dataclass(kw_only=True)
class _Writer(_Reader, IWriter):
    @override
    @contextmanager
    def writer(self, name: str):
        with (self.store.root / f"{name}").open("w") as fh:
            yield fh

    @override
    def save(self, value):
        with self.store.path_to(value.name).open("w") as dst:
            jobpkg.toml.encoder.encode_to(value, dst)

    @override
    def delete(self, name):
        match name:
            case str():
                pass
            case job:
                name = job.name

        path = self.store.path_to(name)
        path.unlink(missing_ok=True)
