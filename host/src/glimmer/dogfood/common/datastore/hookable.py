# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Final, Protocol, override

from glimmer.common.events import Event

from .core import IDatastore, IReader, IWriter, SavedEvent
from .errors import Error

# NOTE: TODO: I'm not in love with this. It's current purpose is to support `preflight`, where it's used to "slice"
# the datastore so that preflight's *children* can use the datastore while being oblivious to preflight itself. See
# `preflight/_check_store.py` for more info.
#
# The key idea here is that `IDatastore`, `IReader`, and `IWriter` are a lot to implement if all you want is some
# slightly different behavior for `get` and `save`, so `Hookable` provides a way to just override those two methods
# without needing to reimplement the whole interface. But it begs the question of why this is so hard in the first
# place. Perhaps we can consider a different design for Datastore where Readers/Writers are standalone objects and
# and aren't created by the datastore, making it easier to hook them?


class Hooks(Protocol):
    def get(self, reader: IReader, model: type) -> object:
        return reader.get(model)

    def save(self, writer: IWriter, value: object, *, details: Any | None = None) -> object:
        return writer.save(value, details=details)


@dataclass(repr=False, kw_only=True, slots=True)
class Hookable(IDatastore):
    parent: Final[IDatastore]
    hooks: Final[Hooks]

    @property
    @override
    def on_saved(self) -> Event[SavedEvent]:
        return self.parent.on_saved

    @contextmanager
    @override
    def reader(self) -> Generator[IReader]:
        with self.parent.reader() as reader:
            yield _Session(store_=self, reader_writer_=reader)

    @contextmanager
    @override
    def writer(self) -> Generator[IWriter]:
        with self.parent.writer() as writer:
            yield _Session(store_=self, reader_writer_=writer)


@dataclass(repr=False, kw_only=True, slots=True)
class _Session(IWriter):
    store_: Final[Hookable]
    reader_writer_: IWriter | IReader

    @override
    def get(self, model):
        return self.store_.hooks.get(self.reader_writer_, model)

    @override
    def save(self, value, *, details=None):
        if not isinstance(self.reader_writer_, IWriter):
            msg = "Cannot call save() in a reader session"
            raise Error(msg)
        return self.store_.hooks.save(self.reader_writer_, value, details=details)

    @override
    def notify_saved(self, value: object, *, details: Any | None = None):
        self.store_.on_saved.emit(
            SavedEvent(
                datastore=self.store_,
                value=value,
                details=details,
            )
        )
