# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import dataclasses
import types
import typing
from ast import TypeVarTuple
from collections.abc import Mapping, MutableMapping, MutableSequence, Sequence
from dataclasses import dataclass, field
from enum import Enum
from types import GenericAlias, MappingProxyType, NoneType, UnionType
from typing import Annotated, Any, Literal, Protocol, TypeAliasType, TypeVar, get_origin

import pydantic


def is_type_alias(annotation: Any) -> bool:
    return isinstance(annotation, TypeAliasType)


def is_literal(a: Any) -> bool:
    return get_origin(a) is Literal


def is_annotated(a: Any) -> bool:
    return get_origin(a) is Annotated


def is_union(annotation: Any) -> bool:
    # This is goofy: https://docs.python.org/3/library/typing.html#typing.Union
    return typing.get_origin(annotation) is typing.Union or typing.get_origin(annotation) is types.UnionType  # pyright: ignore[reportDeprecated]


def is_none(a: Any) -> bool:
    return a is None or a is NoneType


def is_generic_alias(a: Any) -> bool:
    return isinstance(a, (GenericAlias, typing._GenericAlias))  # pyright: ignore[reportAttributeAccessIssue]


def is_tuple(annotation: Any) -> bool:
    return typing.get_origin(annotation) is tuple


def is_sequence(annotation: Any) -> bool:
    return typing.get_origin(annotation) in (Sequence, MutableSequence, list, set, frozenset, tuple)


def is_mapping(annotation: Any) -> bool:
    return typing.get_origin(annotation) in (Mapping, MutableMapping, MappingProxyType, dict)


def is_str(annotation: Any) -> bool:
    return annotation is str


def is_number(annotation: Any) -> bool:
    return annotation in (int, float)


def is_bool(annotation: Any) -> bool:
    return annotation is bool


def is_type(annotation: Any) -> bool:
    return isinstance(annotation, type)


def is_enum(annotation: Any) -> bool:
    return isinstance(annotation, type) and issubclass(annotation, Enum)


def is_pydantic(annotation: Any) -> bool:
    return isinstance(annotation, type) and issubclass(annotation, pydantic.BaseModel)


def is_dataclass(annotation: Any) -> bool:
    return isinstance(annotation, type) and dataclasses.is_dataclass(annotation)


@dataclass
class Visitor(Protocol):
    """Visitor protocol for traversing Python type annotations, walking through basic types, and following references
    to other types. This is used to collect all the types that are transitively reachable from a given root type."""

    _seen: set[Any] = field(default_factory=set, init=False)

    def seen(self, a: Any) -> bool:
        if a in self._seen:
            return True
        self._seen.add(a)
        return False

    def visit(self, a: Any) -> None:
        self.visit_any(a)

    def visit_any(self, a: Any) -> None:
        match a:
            case _ if is_none(a):
                self.visit_none(a)
            case _ if is_literal(a):
                self.visit_literal(a)
            case _ if is_annotated(a):
                self.visit_annotated(a)
            case _ if is_union(a):
                self.visit_union(a)
            case _ if is_generic_alias(a):
                self.visit_generic_alias(a)
            case TypeAliasType():
                self.visit_type_alias(a)
            case TypeVar():
                self.visit_type_var(a)
            case TypeVarTuple():
                self.visit_type_var_tuple(a)
            case type() if issubclass(a, Enum):
                self.visit_enum(a)
            case type() if issubclass(a, pydantic.BaseModel):
                self.visit_pydantic(a)
            case type() if dataclasses.is_dataclass(a):
                self.visit_dataclass(a)
            case type():
                self.visit_type(a)
            case _:
                self.visit_other(a)

    def visit_none(self, a: NoneType) -> None:
        return

    def visit_other(self, a: Any) -> None:
        return

    def visit_literal(self, a: type) -> None:
        for arg in typing.get_args(a):
            self.visit_literal_arg(arg)

    def visit_literal_arg(self, arg: Any) -> None:
        return

    def visit_union(self, a: UnionType) -> None:
        for arg in typing.get_args(a):
            self.visit(arg)

    def visit_type_alias(self, a: TypeAliasType) -> None:
        self.visit(a.__value__)

    def visit_annotated(self, a: Annotated) -> None:
        root, *_ = typing.get_args(a)
        self.visit(root)

    def visit_generic_alias(self, a: GenericAlias) -> None:
        origin = typing.get_origin(a)

        self.visit(origin)

        args = typing.get_args(a)

        self.visit_children(a, *args)

    def visit_type_var(self, a: TypeVar) -> None:
        return

    def visit_type_var_tuple(self, a: TypeVarTuple) -> None:
        return

    def visit_enum(self, a: type[Enum]) -> None:
        self.visit_type(a)

    def visit_pydantic(self, a: type[pydantic.BaseModel]) -> None:
        if self.seen(a):
            return

        self.visit_type(a)

        a.model_rebuild()

        self.visit_children(a, *[field.annotation for field in a.model_fields.values()])

    def visit_dataclass(self, a: type) -> None:
        if self.seen(a):
            return

        self.visit_type(a)

        hinted = typing.get_type_hints(a)

        self.visit_children(a, *[hinted[field.name] for field in dataclasses.fields(a)])

    def visit_children(self, parent: Any, *children: Any) -> None:
        for child in children:
            self.visit(child)

    def visit_type(self, a: type) -> None:
        return
