# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest
from pydantic import ValidationError

from glimmer.base.jsonrpc.method import Method


async def hello(name: str, *, place: str | None = None):
    return name, place


def test_validate_basics():
    m = Method(hello)

    _ = m.validate("hello")
    _ = m.validate("hello", place="world")


def test_validate_type_errors():
    m = Method(hello)

    with pytest.raises(TypeError, match="missing a required argument"):
        _ = m.validate()

    with pytest.raises(TypeError, match="too many positional arguments"):
        _ = m.validate("hello", "world")

    with pytest.raises(TypeError, match="unexpected keyword argument"):
        _ = m.validate("hello", where="world")


def test_validate_validation_errors():
    m = Method(hello)

    with pytest.raises(ValidationError, match="should be a valid string"):
        _ = m.validate(123)

    with pytest.raises(ValidationError, match="should be a valid string"):
        _ = m.validate("hello", place=123)
