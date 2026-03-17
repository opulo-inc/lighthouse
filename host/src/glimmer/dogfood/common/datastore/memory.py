# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections import Counter
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Final, override

from glimmer.common.events import Event

from .core import IDatastore, IReader, IWriter, SavedEvent
from .errors import DoesNotExistError, Error, NotAModelError, NotAValueError


@dataclass(repr=False, kw_only=True, slots=True)
class Memory(IDatastore):
    singletons: Final[dict[type, object]] = field(default_factory=dict, init=False)
    singleton_save_counts: Final[Counter[type]] = field(default_factory=Counter, init=False)

    _on_saved: Event[SavedEvent] = field(default_factory=Event, init=False)

    @property
    @override
    def on_saved(self) -> Event[SavedEvent]:
        return self._on_saved

    @contextmanager
    @override
    def reader(self) -> Generator[IReader]:
        # We use the same session type for both reading and writing since the in-memory datastore doesn't
        # really differentiate, but in a more complex datastore, these might be different (e.g. read-only vs
        # read-write database transactions)
        yield _Session(datastore=self, readonly=True)

    @contextmanager
    @override
    def writer(self, *, silent: bool = False) -> Generator[IWriter]:
        yield _Session(datastore=self, readonly=False, silent=silent)

    def get[T](self, model: type[T]) -> T:
        """
        Shortcut for getting a singleton model directly from the datastore without needing to create a session.
        This is mostly intended for use in tests.
        """
        with self.reader() as session:
            return session.get(model)


@dataclass(repr=False, kw_only=True, slots=True)
class _Session(IWriter):
    datastore: Final[Memory]
    readonly: bool
    silent: bool = False

    @override
    def get(self, model):
        if not isinstance(model, type):
            raise NotAModelError(model)

        value = self.datastore.singletons.get(model)

        if value is None:
            raise DoesNotExistError(model)

        return value

    @override
    def save(self, value, *, details=None):
        if self.readonly:
            msg = "Cannot call save() in a read-only session"
            raise Error(msg)

        if isinstance(value, type):
            raise NotAValueError(value)

        ds = self.datastore
        ds.singletons[type(value)] = value

        if not self.silent:
            ds.singleton_save_counts[type(value)] += 1
            ds.on_saved.emit(SavedEvent(datastore=ds, value=value, details=details))

        return value

    @override
    def notify_saved(self, value: object, *, details: Any | None = None):
        self.datastore.on_saved.emit(
            SavedEvent(
                datastore=self.datastore,
                value=value,
                details=details,
            )
        )
