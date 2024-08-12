# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Never, assert_type

import pytest

from .result import Err, Ok, Result, ResultIsError, is_err, is_ok


def test_ok():
    res = Ok("ok!")

    assert res.unwrap() == "ok!"
    assert res.unwrap_err() is None
    assert res.unwrap_or("default") == "ok!"
    assert bool(res)
    assert res.is_ok()
    assert not res.is_err()
    assert is_ok(res)
    assert not is_err(res)


def test_err():
    res = Err(ValueError("not ok!"))

    with pytest.raises(ValueError, match="not ok!"):
        res.unwrap()

    assert res.is_err()
    assert not bool(res)
    assert not res.is_ok()
    assert is_err(res)
    assert not is_ok(res)


def test_err_primitive():
    res = Err("not ok!")

    with pytest.raises(ResultIsError, match="not ok!"):
        res.unwrap()


def test_typing():
    def inner(*, ok: bool) -> Result[str, ValueError]:
        if ok:
            return Ok("ok!")
        return Err(ValueError("not ok!"))

    result = inner(ok=True)
    _ = assert_type(result, Result[str, ValueError])
    _ = assert_type(result.unwrap(), str)
    _ = assert_type(result.unwrap_err(), ValueError | None)
    _ = assert_type(result.unwrap_or("ok!"), str)

    result = inner(ok=True)
    if is_ok(result):
        _ = assert_type(result, Ok[str])
        _ = assert_type(result.unwrap(), str)
        _ = assert_type(result.unwrap_err(), None)

    result = inner(ok=True)
    if is_err(result):
        _ = assert_type(result, Err[ValueError])
        _ = assert_type(result.unwrap_err(), ValueError)
        _ = assert_type(result.unwrap_or("ok"), str)
        _ = assert_type(result.unwrap(), Never)
