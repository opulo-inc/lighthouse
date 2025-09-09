# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import decimal
from typing import Any

import pytest

from .errors import (
    ConflictingParameterBindingError,
    InvalidParameterNameError,
    InvalidParametersStructureError,
    InvalidParameterValueError,
    MissingParameterAnnotationError,
)
from .method import Method, ParameterBinding


def test_parameter_styles():
    def pos_only(a: int, b: int, c: int, /):
        pass

    m = Method.create(pos_only)
    assert m.binding == ParameterBinding.BY_POSITION

    def kw_only(*, a: int, b: int, c: int):
        pass

    m = Method.create(kw_only)
    assert m.binding == ParameterBinding.BY_NAME

    def unspecified(a: int, b: int, c: int):
        pass

    m = Method.create(unspecified)
    assert m.binding == ParameterBinding.BY_EITHER

    def pos_only_with_unspecified(a: int, b: int, /, c: int):
        pass

    m = Method.create(pos_only_with_unspecified)
    assert m.binding == ParameterBinding.BY_POSITION

    def kw_only_with_unspecified(a: int, b: int, *, c: int):
        pass

    m = Method.create(kw_only_with_unspecified)
    assert m.binding == ParameterBinding.BY_NAME

    def pos_only_var(a: int, b: int, c: int, /, *args: list[str]):
        pass

    m = Method.create(pos_only_var)
    assert m.binding == ParameterBinding.BY_POSITION

    def named_only_var(*, a: int, b: int, c: int, **kwargs: dict[str, str]):
        pass

    m = Method.create(named_only_var)
    assert m.binding == ParameterBinding.BY_NAME

    def mixed(a: int, /, *, b: int):
        pass

    with pytest.raises(ConflictingParameterBindingError):
        _ = Method.create(mixed)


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

    assert Method.create(e.pos_only).binding == ParameterBinding.BY_POSITION
    assert Method.create(e.kw_only).binding == ParameterBinding.BY_NAME
    assert Method.create(e.unspecified).binding == ParameterBinding.BY_EITHER
    assert Method.create(e.pos_only_with_unspecified).binding == ParameterBinding.BY_POSITION
    assert Method.create(e.kw_only_with_unspecified).binding == ParameterBinding.BY_NAME

    with pytest.raises(ConflictingParameterBindingError):
        Method.create(Example.mixed)


def test_missing_annotations():
    def missing_types(a, b, c):
        pass

    with pytest.raises(MissingParameterAnnotationError):
        _ = Method.create(missing_types)


def test_explict_any():
    def explicit_any(a: Any):
        return a

    _ = Method.create(explicit_any)


async def hello(name: str, *, place: str | None = None):
    return name, place


def test_validate_basics():
    m = Method.create(hello)

    _ = m.bind(dict(name="hello"))
    _ = m.bind(dict(name="hello", place="world"))


def test_validate_invocation_errors():
    m = Method.create(hello)

    with pytest.raises(InvalidParameterNameError):
        _ = m.bind(None)

    with pytest.raises(InvalidParametersStructureError):
        _ = m.bind(["hello", "world"])

    with pytest.raises(InvalidParameterNameError):
        _ = m.bind(dict(name="hello", not_valid="world"))


def test_validate_validation_errors():
    m = Method.create(hello)

    with pytest.raises(InvalidParameterValueError, match="should be a valid string"):
        _ = m.bind(dict(name=123))

    with pytest.raises(InvalidParameterValueError, match="should be a valid string"):
        _ = m.bind(dict(name="hello", place=123))


def test_validate_coercion():
    def has_coercion(value: decimal.Decimal):
        pass

    m = Method.create(has_coercion)
    v = m.bind(["123.456"])

    assert isinstance(v.arguments["value"], decimal.Decimal)
    assert v.arguments["value"] == decimal.Decimal("123.456")


def test_validate_single_dict_param():
    def hello_dict(incoming: dict):
        return incoming

    m = Method.create(hello_dict)
    v = m.bind([dict(a=1)])

    assert isinstance(v.arguments["incoming"], dict)
    assert v.arguments["incoming"] == dict(a=1)


@pytest.mark.asyncio
async def test_lambda_nullary():
    nullary_fn = lambda: "hello"
    m = Method.create(nullary_fn)

    assert m.name == "<lambda>"
    assert m.binding == ParameterBinding.BY_EITHER  # This is the correct type for nullary functions

    v = m.bind([])
    assert await m.invoke_async(v) == "hello"


@pytest.mark.asyncio
async def test_positional_lambda():
    pos_fn = lambda a, b, /: a + b

    m = Method.create(pos_fn)
    assert m.binding == ParameterBinding.BY_POSITION

    v = m.bind([1, 2])
    assert await m.invoke_async(v) == 3


@pytest.mark.asyncio
async def test_named_lambda():
    pos_fn = lambda *, a, b: a + b

    m = Method.create(pos_fn)
    assert m.binding == ParameterBinding.BY_NAME

    v = m.bind(dict(a=1, b=2))
    assert await m.invoke_async(v) == 3


@pytest.mark.asyncio
async def test_args_lambda():
    pos_fn = lambda *args: sum(args)

    m = Method.create(pos_fn)
    assert m.binding == ParameterBinding.BY_POSITION

    v = m.bind([1, 2, 3])
    assert await m.invoke_async(v) == 6


@pytest.mark.asyncio
async def test_kwargs_lambda():
    pos_fn = lambda **kwargs: sum(kwargs.values())

    m = Method.create(pos_fn)
    assert m.binding == ParameterBinding.BY_NAME

    v = m.bind(dict(a=1, b=2, c=3))
    assert await m.invoke_async(v) == 6


def test_bind_on_bound_methods():
    class Example:
        def method(self, a: int, b: str):
            return (a, b)

    e = Example()

    m = Method.create(e.method)

    v = m.bind(dict(a=1, b="2"))
    assert m.invoke(v) == (1, "2")
