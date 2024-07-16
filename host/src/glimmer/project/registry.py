# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Base classes and common methods for data modeling persistence"""

# from __future__ import annotations

from contextvars import ContextVar
from typing import Any, Protocol, runtime_checkable
from weakref import WeakValueDictionary

import pydantic
from pydantic_core import core_schema
from ulid import ULID

_REGISTRY_CTX = ContextVar["Registry"]("_REGISTRY_CTX")


def ensure_ulid(val: ULID | str) -> ULID:
    if isinstance(val, str):
        return ULID.from_str(val)
    return val


@runtime_checkable
class HasULID(Protocol):
    ulid: ULID


class Registry:
    def __init__(self):
        super().__init__()
        # Note: this is currently using a weak dict to automatically remove items
        # that aren't strongly referenced. The assumption is that somewhere in
        # the Project/Library tree the item has a strong reference, but if for
        # some reason that doesn't hold, we might have to change this and get
        # more clever.
        self._items = WeakValueDictionary[ULID, Any]()

    def resolve[T](self, ulid_or_str: ULID | str, default: T | None = None) -> T | None:
        ulid: ULID = ensure_ulid(ulid_or_str)
        return self._items.get(ulid, default=default)

    def register(self, item: HasULID):
        self._items[item.ulid] = item

    def remove(self, val: ULID | str | HasULID):
        if isinstance(val, ULID | str):
            ulid = ensure_ulid(val)
        else:
            ulid = val.ulid

        self._items.pop(ulid, None)

    @staticmethod
    def current():
        return _REGISTRY_CTX.get()

    __context_token = None

    def activate(self):
        self.__context_token = _REGISTRY_CTX.set(self)

    def deactivate(self):
        if self.__context_token:
            _REGISTRY_CTX.reset(self.__context_token)

    def __enter__(self):
        self.activate()
        return self

    def __exit__(self, type, value, traceback) -> None:  # noqa: A002
        return self.deactivate()


class RegistryTrackedMixin:
    ulid: ULID = pydantic.Field(default_factory=ULID)

    def model_post_init(self, __context: Any) -> None:
        Registry.current().register(self)

        # Type ignored because technically this mixin could be used without
        # a BaseModel, but in practice it doesn't really happen.
        return super().model_post_init(__context)  # type: ignore

    def __ref_repr__(self) -> str:
        if hasattr(self, "name"):
            return self.name  # type: ignore

        return f"{self.ulid}"


class Ref[T: RegistryTrackedMixin]:
    __slots__: tuple[Any] = ("ulid",)

    ulid: ULID | None

    def __init__(self, val: T | RegistryTrackedMixin | ULID | str | None = None):
        super().__init__()

        ulid: ULID | None = None

        match val:
            case ULID():
                ulid = val
            case RegistryTrackedMixin():
                # Since it isn't possible to use isinstance with a generic TypeVar directly,
                # we cheat and just check if its an instance of the base class, which is good
                # enough for our purposes.
                ulid = val.ulid
            case None | "":
                ulid = None
            case str():
                ulid = ULID.from_str(val)

        self.ulid = ulid

    def get(self, default: T | None = None) -> T | None:
        if not self.ulid:
            return None

        registry = _REGISTRY_CTX.get()
        return registry.resolve(self.ulid, default)

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type[Any], handler: pydantic.GetCoreSchemaHandler
    ) -> core_schema.CoreSchema:
        return core_schema.no_info_wrap_validator_function(
            cls._validate_ref,
            core_schema.union_schema(
                [
                    core_schema.is_instance_schema(Ref),
                    core_schema.is_instance_schema(ULID),
                    core_schema.str_schema(),
                ]
            ),
            serialization=core_schema.plain_serializer_function_ser_schema(lambda x: str(x.ulid) if x.ulid else None),
        )

    @classmethod
    def _validate_ref(cls, value: Any, handler: core_schema.ValidatorFunctionWrapHandler) -> Any:
        ref: Ref

        match value:
            case Ref():
                ref = value
            case RegistryTrackedMixin() | ULID() | str():
                ref = cls(value)
            case _:
                msg = f"Value {value} is not an registry item instance, Ref, ULID, or str"
                raise TypeError(msg)
        return handler(ref)

    def __rich_repr__(self):
        if not self.ulid:
            yield "None"
            return

        class_name = "Invalid"
        resolved = None
        try:
            resolved = self.get()
            class_name = "Invalid" if resolved is None else resolved.__class__.__name__
        except LookupError:
            class_name = "NO REGISTRY"

        addr = f"{class_name}@…{str(self.ulid)[-6:]}"

        if not resolved:
            yield addr, "Null"
            return

        yield addr, resolved.__ref_repr__()
