# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Helpers for converting application and activity state into a serializable format.

This is done so that UI state can use relatively simple and common classes without needing to use serialization-specific
pydantic Models throughout.

NOTE: Much of this is inspired by `cattrs`, but intentionally more simplistic. If we run into too much nonsense with
this implementation, we should switch to cattrs.

Refs:
- https://catt.rs/en/stable/index.html
"""

from __future__ import annotations

import datetime
import decimal
import enum
import fractions
import functools
import ipaddress
import pathlib
import reprlib
import uuid
from base64 import b64encode
from collections import deque
from collections.abc import Buffer, Callable, Hashable
from dataclasses import dataclass, field
from types import EllipsisType, MappingProxyType, NoneType, SimpleNamespace
from typing import Any

import numpy as np
import pydantic
import ulid
from loglady import Logger
from loglady.exception_capture import CapturedException

from glimmer.common import logging, marks
from glimmer.common.dataclasses_ext import DataclassInstance, shallow_asdict
from glimmer.common.functools_ext import SingleDispatchCallable
from glimmer.common.pydantic_ext import SupportsPydanticCoreSchema


@dataclass(kw_only=True, slots=True)
class UnstructureConverter:
    strict: bool = False
    _sd_hooks: SingleDispatchCallable = field(init=False)
    _log: Logger = field(default_factory=lambda: logging.bind(prefix="framework.converter"))

    def __post_init__(self):
        self._sd_hooks = functools.singledispatch(self._convert_any)

    @classmethod
    def create_default(cls, *, strict: bool = False) -> UnstructureConverter:
        converter = UnstructureConverter(strict=strict)
        for hook in _default_hook.targets():
            converter.register_hook(hook)
        return converter

    def _convert_any(self, subject: Any, convert: ConvertFn) -> Any:
        if self.strict:
            return convert_any_raise(subject, convert)
        self._log.warning("unsupported type, converting as repr", type=type(subject))
        return convert_any_repr(subject, convert)

    def register_hook(self, func: ConvertHook):
        self._sd_hooks.register(func)

    def convert(self, subject: Any) -> Any:
        return self._sd_hooks(subject, self.convert)

    __call__ = convert


type ConvertFn = Callable[[Any], Any]
type ConvertHook = Callable[[Any, ConvertFn], Any]

#
# Default hooks
#

_default_hook = marks.create(f"{__name__}.default")


def convert_any_repr(subject: Any, convert: ConvertFn):
    return reprlib.repr(subject)


def convert_any_raise(subject: Any, convert: ConvertFn):
    msg = f"unsupported type {type(subject).__name__!r}"
    raise TypeError(msg)


# primitives are passed through as-is, as are several stdlib types that are easily handled by Pydantic.
@_default_hook
def convert_primitive(
    subject: NoneType  # noqa: FBT001 - it's okay for bool to be positional in this case
    | bool
    | int
    | float
    | str
    | complex
    | decimal.Decimal
    | fractions.Fraction
    | enum.Enum
    | datetime.datetime
    | datetime.date
    | datetime.time
    | datetime.timedelta
    | ipaddress.IPv4Address
    | ipaddress.IPv4Interface
    | ipaddress.IPv4Network
    | ipaddress.IPv6Address
    | ipaddress.IPv6Interface
    | ipaddress.IPv6Network
    | uuid.UUID
    | ulid.ULID,
    convert,
):
    return subject


# bytes are encoded as base64 strings.
@_default_hook
def convert_bytes(subject: bytes | bytearray | Buffer, convert: ConvertFn):
    return b64encode(subject).decode("utf-8")


# Containers are recursively converted


@_default_hook
def convert_concrete_sequences(subject: list | tuple | set | frozenset | deque, convert: ConvertFn):
    return [convert(item) for item in subject]


@_default_hook
def convert_mapping(subject: dict | MappingProxyType, convert: ConvertFn):
    return {k: convert(v) for k, v in subject.items()}


@_default_hook
def convert_simple_namespace(subject: SimpleNamespace, convert: ConvertFn):
    return convert_mapping(subject.__dict__, convert)


@_default_hook
def convert_path(subject: pathlib.Path | pathlib.PurePath | pathlib.PurePosixPath, convert: ConvertFn):
    return str(subject)


@_default_hook
def convert_ellipsis(subject: EllipsisType, convert: ConvertFn):
    return "..."


# pydantic models are passed through as-is
@_default_hook
def convert_pydantic_model(subject: pydantic.BaseModel, convert: ConvertFn):
    return subject


# special classes that implement their own __get_pydantic_core_schema__ are also passed through as-is
@_default_hook
def convert_supports_get_pydantic_core_schema(subject: SupportsPydanticCoreSchema, convert: ConvertFn):
    return subject


# exceptions are converted using Loglady's exception_capture, which helpfully captures an exception's information
# into a simple dataclass- exactly what we need.
@_default_hook
def convert_exception(exc: BaseException, convert: ConvertFn):
    captured_exception = _convert_exception_maybe_cache(exc)
    converted_exception = convert_dataclass(captured_exception, convert)
    return converted_exception


def _convert_exception_maybe_cache(exc: BaseException) -> CapturedException:
    # NOTE: It's possible for subclasses of exception to be unhashable (such is the case with dataclasses).
    if isinstance(exc, Hashable):  # pyright: ignore[reportUnnecessaryIsInstance]
        return _convert_exception_cached(exc)
    return CapturedException.create(exc)


@functools.lru_cache(maxsize=32)
def _convert_exception_cached(exc: BaseException) -> CapturedException:
    # NOTE: We would use a weakkeydictionary here, but Exception objects are not weakrefable. Instead, we use LRU
    # cache with a relatively small size, just to avoid recomputing the same exception multiple times within a short
    # period.
    return CapturedException.create(exc)


# dataclasses are recursively destructured
@_default_hook
def convert_dataclass(subject: DataclassInstance, convert: ConvertFn):
    converted = {k: convert(v) for k, v in shallow_asdict(subject).items()}

    # Special case of a dataclass exception: merge the exception information with the dataclass fields. Note that
    # this hook will be called because such a class would have an MRO that looks like
    # CustomError -> DataclassInstance -> ... -> Exception -> BaseException, so it finds the DataclassInstance first.
    if isinstance(subject, BaseException):
        converted |= convert_exception(subject, convert)

    return converted


# Numpy scalars are passed through as-is
@_default_hook
def convert_numpy_scalar(subject: np.generic, convert: ConvertFn):
    return subject


# Numpy arrays are not serialized by default
@_default_hook
def convert_numpy_array(subject: np.ndarray, convert: ConvertFn):
    return repr(subject)
