# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

import pydantic
import pydantic_core
import pytest

from .pydantic_ext import custom_type_as_dict_schema, model_diff, model_replace


class ExampleState(pydantic.BaseModel):
    a: int = 1
    b: dict[str, str] = pydantic.Field(default_factory=dict)
    c: ExampleState | None = None


class TestModelReplace:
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

    def test_partial_nested_models(self):
        val = ExampleState(a=2, c=ExampleState(a=4))

        result = model_replace(val, ExampleState(c=ExampleState(a=5)))

        assert result.a == 2
        assert result.c is not None
        assert result.c.a == 5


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


class CustomType:
    def __init__(self, a: int, b: str):
        super().__init__()
        self.a = a
        self.b = b

    @override
    def __eq__(self, other: object) -> bool:
        return self.__dict__ == other.__dict__

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: type, handler: pydantic.GetCoreSchemaHandler
    ) -> pydantic_core.core_schema.CoreSchema:
        return custom_type_as_dict_schema(
            cls=cls,
            fields=dict(a=int, b=str),
            handler=handler,
        )


def test_custom_type_as_dict():
    adapter = pydantic.TypeAdapter(CustomType)
    inst0 = CustomType(1, "2")

    assert adapter.validate_python(inst0) is inst0
    assert adapter.validate_python(inst0) == inst0
    assert adapter.dump_json(inst0) == b'{"a":1,"b":"2"}'
    assert adapter.dump_python(inst0) == dict(a=1, b="2")
    assert adapter.validate_json(adapter.dump_json(inst0)) == inst0
