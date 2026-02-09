# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Extensions for dataclasses"""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from dataclasses import (
    _MISSING_TYPE,  # pyright: ignore[reportPrivateUsage]
    MISSING,
    Field,
    fields,
)
from typing import Any, ClassVar, Protocol, runtime_checkable

# typedefs and aliases for dataclass stuff, since the standard library does not provide them and typeshed's are hidden.


@runtime_checkable
class DataclassInstance(Protocol):
    __dataclass_fields__: ClassVar[dict[str, Field[Any]]]


class DefaultFactory[T](Protocol):
    def __call__(self) -> T: ...


type MISSING_TYPE = _MISSING_TYPE


def shallow_asdict(obj: DataclassInstance) -> dict[str, Any]:
    """Similar to `dataclasses.asdict()`, but does not recurse or copy objects.

    An example use case for this is a dataclass that acts as a fancy `TypedDict` for collecting keyword args for
    methods.
    """
    return {field.name: getattr(obj, field.name) for field in dataclasses.fields(obj)}


def reset_fields(obj: DataclassInstance, *, exclude: Sequence[str] | None = None):
    exclude_set = set(exclude or ())

    for field in fields(obj):
        if field.name in exclude_set:
            continue

        if not field.init:
            continue

        if field.default_factory is not MISSING:
            default = field.default_factory()
        else:
            default = field.default

        if default is MISSING:
            continue

        setattr(obj, field.name, default)
