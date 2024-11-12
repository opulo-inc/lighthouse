# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
A simple Result (Ok/Err) implementation used to make errors explicit first-class citizens that must be handled.

Refs:
- https://github.com/MaT1g3R/option/blob/master/option/result.py
- https://github.com/felixhammerl/resultify/blob/master/resultify/__init__.py
- https://github.com/rustedpy/result/blob/main/src/result/result.py
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from types import NoneType
from typing import Any, Never, final, override

from typing_extensions import TypeIs

type _Unbound = Any


class Result[OkT, ErrT]:
    __slots__ = ("_value",)
    __match_args__ = ("_value",)

    def __init__(self, value: OkT | ErrT):
        """Do not call directly, use `Ok()` or `Err()`"""
        self._value = value
        super().__init__()

    def unwrap(self) -> OkT: ...
    def unwrap_err(self) -> ErrT | None: ...
    def unwrap_or(self, default: OkT) -> OkT: ...

    def __bool__(self) -> bool: ...

    def is_ok(self) -> bool:
        return bool(self)

    def is_err(self) -> bool:
        return not bool(self)


@final
class Ok[ValueT](Result[ValueT, _Unbound]):
    def __init__(self, value: ValueT = None):
        super().__init__(value)

    @override
    def unwrap(self) -> ValueT:
        return self._value

    @override
    def unwrap_err(self) -> NoneType:
        return None

    @override
    def unwrap_or(self, default: ValueT) -> ValueT:
        return self._value

    @override
    def __bool__(self):
        return True

    @override
    def __repr__(self):
        return f"<Ok {self._value!r}>"


@final
class Err[ErrorT](Result[_Unbound, ErrorT]):
    def __init__(self, error: ErrorT):
        super().__init__(error)

    @override
    def unwrap(self) -> Never:
        if isinstance(self._value, Exception):
            raise self._value
        raise ResultIsError(self._value)

    @override
    def unwrap_err(self) -> ErrorT:
        return self._value

    @override
    def unwrap_or[ValueT](self, default: ValueT) -> ValueT:
        return default

    @override
    def __bool__(self):
        return False

    @override
    def __repr__(self):
        return f"<Err {self._value!r}>"


class ResultIsError(Exception):
    """Exception raised when an `Err` is created with a value that isn't an Exception."""


# Type narrowing helper functions. Unfortunately, these can't be done as methods on the class itself due to limitations
# on Python's typing system.
# See https://peps.python.org/pep-0742/


def is_ok[OkT](result: Result[OkT, _Unbound]) -> TypeIs[Ok[OkT]]:
    return result.is_ok()


def is_err[ErrT](result: Result[_Unbound, ErrT]) -> TypeIs[Err[ErrT]]:
    return result.is_err()


def any_err[ErrT](*results: Result[_Unbound, ErrT]) -> Err[ErrT] | None:
    for result in results:
        if is_err(result):
            return result
    return None


# Other helpers


def unwrapped[**P, R](fn: Callable[P, Result[R, Any]]) -> Callable[P, R]:
    """Given a function that returns a Result, returns a new function that will invoke the original function and
    immediately unwrap the result"""

    @functools.wraps(fn, assigned=("__module__", "__name__", "__qualname__", "__doc__"))
    def call_and_unwrap(*args: P.args, **kwargs: P.kwargs) -> R:
        return fn(*args, **kwargs).unwrap()

    return call_and_unwrap
