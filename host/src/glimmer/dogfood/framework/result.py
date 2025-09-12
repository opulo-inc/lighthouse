# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""

Refs:
- https://github.com/flutter/samples/blob/main/compass_app/app/lib/utils/result.dart
- https://github.com/overflowy/safe-result
"""

from __future__ import annotations

from dataclasses import InitVar, dataclass, field
from typing import Any, Generic, TypeIs, TypeVar

V_co = TypeVar("V_co", covariant=True)
E_co = TypeVar("E_co", covariant=True, bound=Exception, default=Exception)


@dataclass(frozen=True, slots=True)
class Ok(Generic[V_co]):  # noqa: UP046 - We have to use Generic because V_co needs to be covariant.
    value: V_co


@dataclass(frozen=True, slots=True)
class Err(Generic[E_co]):
    error: E_co

    cause: InitVar[BaseException | None] = field(default=None, kw_only=True)

    def __post_init__(self, cause: BaseException | None):
        if cause is not None:
            self.error.__cause__ = cause


type Result[V, E: Exception = Exception] = Ok[V] | Err[E]


def is_ok[V = Any, E: Exception = Exception](result: Result[V, E] | None) -> TypeIs[Ok[V]]:
    return isinstance(result, Ok)


def is_err[V = Any, E: Exception = Exception](result: Result[V, E] | None) -> TypeIs[Err[E]]:
    return isinstance(result, Err)


def is_err_type[E: Exception](result: Result[Any, Exception] | None, err_type: type[E]) -> TypeIs[Err[E]]:
    return is_err(result) and isinstance(result.error, err_type)
