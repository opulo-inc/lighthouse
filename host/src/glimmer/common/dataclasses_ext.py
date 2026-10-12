# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Extensions for dataclasses"""

from __future__ import annotations

import dataclasses
from collections.abc import Generator, Iterator, Mapping, Sequence
from dataclasses import (
    _MISSING_TYPE,  # pyright: ignore[reportPrivateUsage]
    MISSING,
    Field,
    dataclass,
    fields,
)
from typing import Any, ClassVar, Protocol, override, runtime_checkable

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


def changes[T: DataclassInstance](
    a: T,
    b: T,
    *,
    include: Sequence[str] | None = None,
    exclude: Sequence[str] | None = None,
) -> ChangeSet:
    """Compares two dataclass instances of the same type and returns a `ChangeSet` containing the differences."""
    return ChangeSet(changes={change.name: change for change in iter_changes(a, b, include=include, exclude=exclude)})


def iter_changes[T: DataclassInstance](
    a: T,
    b: T,
    *,
    include: Sequence[str] | None = None,
    exclude: Sequence[str] | None = None,
) -> Generator[Change]:
    """Yields the changed fields between two dataclass instances of the same type."""

    include_set = set(include or ())
    exclude_set = set(exclude or ())

    for field in fields(a):
        if include_set and field.name not in include_set:
            continue
        if field.name in exclude_set:
            continue

        a_value = getattr(a, field.name)
        b_value = getattr(b, field.name)
        if a_value != b_value:
            yield Change(field=field, old=a_value, new=b_value)


@dataclass(frozen=True, kw_only=True, slots=True)
class ChangeSet:
    changes: Mapping[str, Change]

    def any(self, *fields: str) -> bool:
        return any(field in self.changes for field in fields)

    def all(self, *fields: str) -> bool:
        return all(field in self.changes for field in fields)

    def __contains__(self, key: str) -> bool:
        return key in self.changes

    def __getitem__(self, key: str) -> Change:
        return self.changes[key]

    def __iter__(self) -> Iterator[Change]:
        return iter(self.changes.values())


@dataclass(frozen=True, kw_only=True, slots=True)
class Change:
    field: Field
    old: Any
    new: Any

    @property
    def name(self) -> str:
        return self.field.name

    @override
    def __str__(self):
        return f"{self.name}: {self.old} -> {self.new}"

    @override
    def __eq__(self, other: Any) -> bool:
        match other:
            case Change(field=self.field, old=self.old, new=self.new):
                return True
            case Change():
                return False
            case (self.old, self.new):
                return True
            case (_, _):
                return False
            case _:
                msg = f"Cannot compare Change with {type(other)!r}"
                raise ValueError(msg)

    @override
    def __hash__(self) -> int:
        return hash((self.field, self.old, self.new))
