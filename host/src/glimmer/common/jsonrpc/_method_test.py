# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import decimal
from typing import Any

import pytest

from ._method import InvalidMethodError, Method, MethodValidationError


def test_parameter_styles():
    def pos_only(a: int, b: int, c: int, /):
        pass

    m = Method(pos_only)
    assert m.param_style == Method.POSITIONAL

    def kw_only(*, a: int, b: int, c: int):
        pass

    m = Method(kw_only)
    assert m.param_style == Method.NAMED

    def unspecified(a: int, b: int, c: int):
        pass

    m = Method(unspecified)
    assert m.param_style == Method.POSITIONAL_OR_NAMED

    def pos_only_with_unspecified(a: int, b: int, /, c: int):
        pass

    m = Method(pos_only_with_unspecified)
    assert m.param_style == Method.POSITIONAL

    def kw_only_with_unspecified(a: int, b: int, *, c: int):
        pass

    m = Method(kw_only_with_unspecified)
    assert m.param_style == Method.NAMED

    def pos_only_var(a: int, b: int, c: int, /, *args: list[str]):
        pass

    m = Method(pos_only_var)
    assert m.param_style == Method.POSITIONAL

    def named_only_var(*, a: int, b: int, c: int, **kwargs: dict[str, str]):
        pass

    m = Method(named_only_var)
    assert m.param_style == Method.NAMED

    def mixed(a: int, /, *, b: int):
        pass

    with pytest.raises(InvalidMethodError, match="can not have both"):
        _ = Method(mixed)


def test_missing_annotations():
    def missing_types(a, b, c):
        pass

    with pytest.raises(InvalidMethodError, match="Missing type annotation"):
        _ = Method(missing_types)


def test_explict_any():
    def explicit_any(a: Any):
        return a

    _ = Method(explicit_any)


async def hello(name: str, *, place: str | None = None):
    return name, place


def test_validate_basics():
    m = Method(hello)

    _ = m.validate(dict(name="hello"))
    _ = m.validate(dict(name="hello", place="world"))


def test_validate_invocation_errors():
    m = Method(hello)

    with pytest.raises(MethodValidationError, match="missing a required argument"):
        _ = m.validate(None)

    with pytest.raises(MethodValidationError, match="should be a dict"):
        _ = m.validate(["hello", "world"])

    with pytest.raises(MethodValidationError, match="unexpected keyword argument"):
        _ = m.validate(dict(name="hello", not_valid="world"))


def test_validate_validation_errors():
    m = Method(hello)

    with pytest.raises(MethodValidationError, match="should be a valid string"):
        _ = m.validate(dict(name=123))

    with pytest.raises(MethodValidationError, match="should be a valid string"):
        _ = m.validate(dict(name="hello", place=123))


def test_validate_coercion():
    def has_coercion(value: decimal.Decimal):
        pass

    m = Method(has_coercion)
    v = m.validate(["123.456"])

    assert isinstance(v.arguments["value"], decimal.Decimal)
    assert v.arguments["value"] == decimal.Decimal("123.456")


def test_validate_single_dict_param():
    def hello_dict(incoming: dict):
        return incoming

    m = Method(hello_dict)
    v = m.validate([dict(a=1)])

    assert isinstance(v.arguments["incoming"], dict)
    assert v.arguments["incoming"] == dict(a=1)


@pytest.mark.asyncio()
async def test_lambda_nullary():
    nullary_fn = lambda: "hello"  # noqa: E731

    m = Method(nullary_fn)

    assert m.name == "<lambda>"
    assert m.param_style == Method.POSITIONAL_OR_NAMED  # This is the correct type for nullary functions

    v = m.validate([])
    assert await m.call(v) == "hello"


@pytest.mark.asyncio()
async def test_positional_lambda():
    pos_fn = lambda a, b, /: a + b  # noqa: E731

    m = Method(pos_fn)
    assert m.param_style == Method.POSITIONAL

    v = m.validate([1, 2])
    assert await m.call(v) == 3


@pytest.mark.asyncio()
async def test_named_lambda():
    pos_fn = lambda *, a, b: a + b  # noqa: E731

    m = Method(pos_fn)
    assert m.param_style == Method.NAMED

    v = m.validate(dict(a=1, b=2))
    assert await m.call(v) == 3


@pytest.mark.asyncio()
async def test_args_lambda():
    pos_fn = lambda *args: sum(args)  # noqa: E731

    m = Method(pos_fn)
    assert m.param_style == Method.POSITIONAL

    v = m.validate([1, 2, 3])
    assert await m.call(v) == 6


@pytest.mark.asyncio()
async def test_kwargs_lambda():
    pos_fn = lambda **kwargs: sum(kwargs.values())  # noqa: E731

    m = Method(pos_fn)
    assert m.param_style == Method.NAMED

    v = m.validate(dict(a=1, b=2, c=3))
    assert await m.call(v) == 6
