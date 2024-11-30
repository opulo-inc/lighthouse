# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
import pytest

from .pydantic import model_diff, model_replace


class ExampleState(pydantic.BaseModel):
    a: int = 1
    b: dict[str, str] = pydantic.Field(default_factory=dict)


class TestModelUpdate:
    def test_kwargs(self):
        val = ExampleState(b=dict(three="four"))

        result = model_replace(val, a=42)

        assert result is not val
        assert result.a == 42
        assert result.b == dict(three="four")

    def test_kwargs_validation(self):
        val = ExampleState(b=dict(three="four"))

        with pytest.raises(pydantic.ValidationError):
            model_replace(val, a="adfafas")

    def test_partial(self):
        val = ExampleState(b=dict(three="four"))

        result = model_replace(val, ExampleState(a=42))

        assert result is not val
        assert result.a == 42
        assert result.b == dict(three="four")


class ExampleDiff(pydantic.BaseModel):
    a: int = 1
    b: str = "2"
    c: list[str] = ["3", "4"]


class TestModelDiff:
    def test_model_diff_same(self):
        a = ExampleDiff()
        b = ExampleDiff()
        assert model_diff(a, b) == {}

    def test_model_diff_partially_different(self):
        a = ExampleDiff()
        b = ExampleDiff(b="3", c=["5"])
        assert model_diff(a, b) == dict(b="3", c=["5"])
