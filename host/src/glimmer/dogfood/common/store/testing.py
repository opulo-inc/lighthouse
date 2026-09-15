# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import dataclasses
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, cast


@dataclass(frozen=True)
class _DatastoreStubBase:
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
        bases=(_DatastoreStubBase,),
        frozen=True,
        kw_only=True,
        slots=True,
    )
    return cast(DS, DynDatastore(**kwargs))
