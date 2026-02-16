# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import decimal
from typing import Any

import pytest

from .errors import (
    InvalidParameterBindingError,
    InvalidParameterNameError,
    InvalidParameterValueError,
    InvalidSyncAsyncMethodError,
    MissingParameterAnnotationError,
)
from .method import AsyncMethod, SyncMethod


def test_invalid_sync_async():
    async def async_fn():
        pass

    def sync_fn():
        pass

    with pytest.raises(InvalidSyncAsyncMethodError):
        _ = SyncMethod.create(async_fn)

    with pytest.raises(InvalidSyncAsyncMethodError):
        _ = AsyncMethod.create(sync_fn)  # pyright: ignore[reportArgumentType]


def test_parameter_styles():
    def unspecified(a: int, b: int, c: int):
        pass

    assert SyncMethod.create(unspecified)

    def kw_only(*, a: int, b: int, c: int):
        pass

    assert SyncMethod.create(kw_only)

    def pos_only(a: int, b: int, c: int, /):
        pass

    with pytest.raises(InvalidParameterBindingError):
        SyncMethod.create(pos_only)

    def pos_only_with_unspecified(a: int, b: int, /, c: int):
        pass

    with pytest.raises(InvalidParameterBindingError):
        SyncMethod.create(pos_only_with_unspecified)

    def kw_only_with_unspecified(a: int, b: int, *, c: int):
        pass

    assert SyncMethod.create(kw_only_with_unspecified)

    def pos_var(a: int, b: int, c: int, *args: list[str]):
        pass

    with pytest.raises(InvalidParameterBindingError):
        SyncMethod.create(pos_var)

    def named_only_var(*, a: int, b: int, c: int, **kwargs: dict[str, str]):
        pass

    assert SyncMethod.create(named_only_var)

    def mixed(a: int, /, *, b: int):
        pass

    with pytest.raises(InvalidParameterBindingError):
        _ = SyncMethod.create(mixed)


def test_parameter_styles_on_methods():
    class Example:
        def pos_only(self, a: int, b: int, c: int, /):
            pass

        def kw_only(self, *, a: int, b: int, c: int):
            pass

        def unspecified(self, a: int, b: int, c: int):
            pass

        def pos_only_with_unspecified(self, a: int, b: int, /, c: int):
            pass

        def kw_only_with_unspecified(self, a: int, b: int, *, c: int):
            pass

        def mixed(self, a: int, /, *, b: int):
            pass

    e = Example()

    with pytest.raises(InvalidParameterBindingError):
        SyncMethod.create(e.pos_only)

    assert SyncMethod.create(e.kw_only)
    assert SyncMethod.create(e.unspecified)

    with pytest.raises(InvalidParameterBindingError):
        SyncMethod.create(e.pos_only_with_unspecified)

    assert SyncMethod.create(e.kw_only_with_unspecified)

    with pytest.raises(InvalidParameterBindingError):
        SyncMethod.create(Example.mixed)


def test_missing_annotations():
    def missing_types(a, b, c):
        pass

    with pytest.raises(MissingParameterAnnotationError):
        _ = SyncMethod.create(missing_types)


def test_explict_any():
    def explicit_any(a: Any):
        return a

    _ = SyncMethod.create(explicit_any)


async def hello(name: str, *, place: str | None = None):
    return name, place


def test_validate_basics():
    m = AsyncMethod.create(hello)

    _ = m.bind(dict(name="hello"))
    _ = m.bind(dict(name="hello", place="world"))


def test_validate_invocation_errors():
    m = AsyncMethod.create(hello)

    with pytest.raises(InvalidParameterNameError):
        _ = m.bind(None)

    with pytest.raises(InvalidParameterNameError):
        _ = m.bind(dict(name="hello", not_valid="world"))


def test_validate_validation_errors():
    m = AsyncMethod.create(hello)

    with pytest.raises(InvalidParameterValueError, match="should be a valid string"):
        _ = m.bind(dict(name=123))

    with pytest.raises(InvalidParameterValueError, match="should be a valid string"):
        _ = m.bind(dict(name="hello", place=123))


def test_validate_coercion():
    def has_coercion(value: decimal.Decimal):
        pass

    m = SyncMethod.create(has_coercion)
    v = m.bind(dict(value="123.456"))

    assert isinstance(v.arguments["value"], decimal.Decimal)
    assert v.arguments["value"] == decimal.Decimal("123.456")


def test_validate_single_dict_param():
    def hello_dict(incoming: dict):
        return incoming

    m = SyncMethod.create(hello_dict)
    v = m.bind(dict(incoming=dict(a=1)))

    assert isinstance(v.arguments["incoming"], dict)
    assert v.arguments["incoming"] == dict(a=1)


def test_lambda_nullary():
    nullary_fn = lambda: "hello"
    m = SyncMethod.create(nullary_fn)

    assert m.name == "<lambda>"

    v = m.bind(None)
    assert m.invoke(v) == "hello"


def test_positional_lambda():
    pos_fn = lambda a, b, /: a + b

    with pytest.raises(InvalidParameterBindingError):
        SyncMethod.create(pos_fn)


def test_named_lambda():
    pos_fn = lambda *, a, b: a + b

    m = SyncMethod.create(pos_fn)

    v = m.bind(dict(a=1, b=2))
    assert m.invoke(v) == 3


def test_args_lambda():
    pos_fn = lambda *args: sum(args)

    with pytest.raises(InvalidParameterBindingError):
        SyncMethod.create(pos_fn)


@pytest.mark.asyncio
async def test_kwargs_lambda():
    pos_fn = lambda **kwargs: sum(kwargs.values())

    m = SyncMethod.create(pos_fn)

    v = m.bind(dict(a=1, b=2, c=3))
    assert m.invoke(v) == 6


def test_bind_on_bound_methods():
    class Example:
        def method(self, a: int, b: str):
            return (a, b)

    e = Example()

    m = SyncMethod.create(e.method)

    v = m.bind(dict(a=1, b="2"))
    assert m.invoke(v) == (1, "2")
