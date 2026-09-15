# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import dataclasses
import threading
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Protocol, cast


class IDatastore[RO, RW](Protocol):
    """Simple base interface for a group of stores, providing read-only and read-write access."""

    @contextmanager
    def ro(self) -> Generator[RO]: ...

    @contextmanager
    def rw(self) -> Generator[RW]: ...


@dataclass(frozen=True)
class _StubBase:
    _mu: threading.RLock = field(default_factory=threading.RLock, init=False)

    @contextmanager
    def ro(self):
        yield self

    @contextmanager
    def rw(self):
        with self._mu:
            yield self


def create_datastore_stub[DS](cls: type[DS], **kwargs: Any) -> DS:
    """Creates a sub datastore from the given Datastore interface, intended to be used in tests to make things a little easier."""

    DynDatastore = dataclasses.make_dataclass(  # noqa: N806
        cls_name=f"{cls.__name__}Stub",
        fields=kwargs.keys(),
        bases=(_StubBase,),
        frozen=True,
        kw_only=True,
        slots=True,
    )
    return cast(DS, DynDatastore(**kwargs))
