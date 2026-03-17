# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Protocol, overload, runtime_checkable

from glimmer.common.events import Event

from .errors import DoesNotExistError

# NOTE: TODO: Datastore is currently *extremely* barebones, providing just enough functionality to support initial
# features. Notably, it only supports singleton models, and doesn't have any concept of deleting or querying models.
# It also doesn't have any built-in validation or schema enforcement, so it's really just a simple key-value store with
# some eventing around it. In the future, we may want to add more capabilities.


@dataclass(kw_only=True, repr=False, slots=True, frozen=True)
class SavedEvent:
    datastore: IDatastore
    value: object
    details: Any | None = None


class IDatastore(Protocol):
    @property
    def on_saved(self) -> Event[SavedEvent]: ...

    @contextmanager
    def reader(self) -> Generator[IReader]:
        """Creates a session for reading the datastore."""
        ...

    @contextmanager
    def writer(self) -> Generator[IWriter]:
        """Creates a session for modifying the datastore."""
        ...


@runtime_checkable
class IReader(Protocol):
    def get[T](self, model: type[T]) -> T:
        """Get a singleton model from the datastore.

        Raises:
        - `NotFoundError` if the model is not found and no default is provided.
        - `InvalidModelError` if the model is not a recognized model type.
        - `NotAModelError` if the model argument is not a type/class.
        """
        ...

    @overload
    def get_or[T](self, model: type[T], *, default: T) -> T: ...
    @overload
    def get_or[T](self, model: type[T], default: None = None) -> T | None: ...

    def get_or[T](self, model: type[T], default: T | None = None) -> T | None:
        """Convenience method for getting a singleton model with a default value."""
        try:
            return self.get(model)
        except DoesNotExistError:
            return default


@runtime_checkable
class IWriter(IReader, Protocol):
    def save[T: Any](self, value: T, *, details: Any | None = None) -> T:
        """Saves the given model to the datastore.

        In cases of singletons, they're often memory-backed so modifying does not necessary require `save()`, but
        without calling `save()`, the datastore will not emit any events related to the model being saved, which may be
        important for triggering other actions in the system.

        Raises:
        - `InvalidModelError` if the model is not a recognized model type.
        - `NotAValueError` if the value is not an instance of a model class.
        """
        ...

    def notify_saved(self, value: object, *, details: Any | None = None) -> None:
        """Emits a saved event for the given value.

        This is generally called automatically by `save()`, but there may be instances where you'd like to emit an
        event without explicitly calling save.
        """
        ...
