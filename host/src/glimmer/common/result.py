# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""
**Simple** result container, representing the result of some process that can succeed or fail.

This should **not** be used in place of exceptions for exceptional circumstances. It should instead be used for known
failure outcomes where it is useful for the caller to react. A good example is something that runs vision detection
code against an image - it could either find something or nothing, and neither case is "exceptional" but the nothing
case is distinct.

Refs:
- https://doc.rust-lang.org/std/result/enum.Result.html
- https://github.com/flutter/samples/blob/main/compass_app/app/lib/utils/result.dart
- https://github.com/overflowy/safe-result
- https://github.com/dry-python/returns
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Generic, TypeIs, TypeVar, overload

V_co = TypeVar("V_co", covariant=True)
E_co = TypeVar("E_co", covariant=True, default=Exception)


@dataclass(frozen=True, slots=True)
class Ok(Generic[V_co]):  # noqa: UP046 - We have to use Generic because V_co needs to be covariant.
    value: V_co


@dataclass(frozen=True, slots=True)
class Err(Generic[E_co]):
    error: E_co


type Result[V, E = Exception] = Ok[V] | Err[E]


def is_ok[V = Any, E = Any](result: Result[V, E] | None) -> TypeIs[Ok[V]]:
    return isinstance(result, Ok)


def is_err[V = Any, E = Any](result: Result[V, E] | None) -> TypeIs[Err[E]]:
    return isinstance(result, Err)


def is_err_type[E = Any](result: Result[Any, Any] | None, err_type: type[E]) -> TypeIs[Err[E]]:
    return is_err(result) and isinstance(result.error, err_type)


def unwrap[V = Any, E: Exception = Exception](result: Result[V, E]) -> V:
    match result:
        case Ok(value):
            return value
        case Err(error):
            raise error


def unwrap_or[V = Any](result: Result[V, Any], default: V) -> V:
    match result:
        case Ok(value):
            return value
        case Err():
            return default


def map_ok[V = Any, E = Any, U = Any](result: Result[V, E], fn: Callable[[V], U]) -> Result[U, E]:
    match result:
        case Ok(value):
            return Ok(fn(value))
        case Err():
            return result


def map_err[V = Any, E = Any, F = Any](result: Result[V, E], fn: Callable[[E], F]) -> Result[V, F]:
    match result:
        case Ok():
            return result
        case Err(error):
            return Err(fn(error))


@overload
def map_either[V = Any, E = Any, U = Any, F = Any](
    result: Result[V, E], ok_fn: Callable[[V], U], err_fn: Callable[[E], F]
) -> Result[U, F]: ...


@overload
def map_either[V = Any, E = Any, U = Any, F = Any](
    result: Result[V, E] | None, ok_fn: Callable[[V], U], err_fn: Callable[[E], F]
) -> Result[U, F] | None: ...


def map_either[V = Any, E = Any, U = Any, F = Any](
    result: Result[V, E] | None, ok_fn: Callable[[V], U], err_fn: Callable[[E], F]
) -> Result[U, F] | None:
    match result:
        case Ok(value):
            return Ok(ok_fn(value))
        case Err(error):
            return Err(err_fn(error))
        case None:
            return None
