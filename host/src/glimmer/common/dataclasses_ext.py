# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Extensions for dataclasses"""

from __future__ import annotations

import dataclasses
import typing
from collections.abc import Mapping, Sequence
from dataclasses import (
    _MISSING_TYPE,  # pyright: ignore[reportPrivateUsage]
    MISSING,
    Field,
    dataclass,
    fields,
)
from types import MappingProxyType
from typing import Any, ClassVar, Protocol, TypeAliasType, runtime_checkable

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


def fields_with_type_hints(
    dataclass_or_instance: DataclassInstance | type[DataclassInstance],
) -> Mapping[str, FieldWithTypeHint]:
    """Gets dataclass fields with their type hints reified - forward references are resolved."""
    if isinstance(dataclass_or_instance, type):
        dataclass = dataclass_or_instance
    else:
        dataclass = dataclass_or_instance.__class__

    raw_fields = fields(dataclass)
    hints = typing.get_type_hints(dataclass)
    hinted_fields: dict[str, FieldWithTypeHint] = {}

    for raw_field in raw_fields:
        field_hint = hints.get(raw_field.name, raw_field.type)
        hinted_field = FieldWithTypeHint(
            name=raw_field.name,
            type=field_hint,
            default=raw_field.default,
            default_factory=raw_field.default_factory,
            init=raw_field.init,
            repr=raw_field.repr,
            hash=raw_field.hash,
            compare=raw_field.compare,
            metadata=raw_field.metadata,
            kw_only=raw_field.kw_only,
        )
        hinted_fields[hinted_field.name] = hinted_field

    return hinted_fields


@dataclass
class FieldWithTypeHint:
    """A dataclass field with its reified type hint."""

    name: str
    type: type | TypeAliasType
    default: Any | MISSING_TYPE
    default_factory: DefaultFactory[Any] | MISSING_TYPE
    init: bool
    repr: bool
    hash: bool | None
    compare: bool
    metadata: MappingProxyType[Any, Any]
    kw_only: bool | MISSING_TYPE
