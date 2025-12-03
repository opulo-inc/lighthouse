# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import datetime
import enum
import reprlib
from base64 import b64encode
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pydantic
import pytest

from glimmer.common.geometry import Vec2

from .unstructure_converter import UnstructureConverter


class ExampleIntEnum(enum.IntEnum):
    one = enum.auto()


def test_convert_unsupported_type():
    c = UnstructureConverter.create_default(strict=True)
    with pytest.raises(TypeError, match="unsupported type 'object'"):
        c.convert(object())

    c = UnstructureConverter.create_default(strict=False)
    subject = object()
    assert c.convert(subject) == reprlib.repr(subject)


def test_convert_primitives():
    c = UnstructureConverter.create_default()
    assert c.convert(None) is None
    assert c.convert(True) is True  # noqa: FBT003
    assert c.convert(1) == 1
    assert c.convert(1.2) == 1.2
    assert c.convert("hello") == "hello"
    assert c.convert(1.2j) == 1.2j
    assert c.convert(ExampleIntEnum.one) == ExampleIntEnum.one
    assert c.convert(datetime.datetime(2023, 10, 1, 12, 0)) == datetime.datetime(2023, 10, 1, 12, 0)  # noqa: DTZ001
    assert c.convert(datetime.date(2023, 10, 1)) == datetime.date(2023, 10, 1)
    assert c.convert(datetime.time(12, 0)) == datetime.time(12, 0)
    assert c.convert(datetime.timedelta(days=1)) == datetime.timedelta(days=1)


def test_convert_bytes():
    c = UnstructureConverter.create_default()
    expected = b64encode(b"hello").decode("utf-8")
    assert c.convert(b"hello") == expected
    assert c.convert(bytearray(b"hello")) == expected
    assert c.convert(memoryview(b"hello")) == expected


def test_convert_path():
    c = UnstructureConverter.create_default()
    assert c.convert(Path("/root")) == "/root"


def test_convert_special_builtins():
    c = UnstructureConverter.create_default()
    assert c.convert(Ellipsis) == "..."
    assert c.convert(...) == "..."


def test_convert_pydantic_model():
    c = UnstructureConverter.create_default()

    class ExampleModel(pydantic.BaseModel):
        name: str

    model = ExampleModel(name="test")
    assert c.convert(model) == model


def test_convert_pydantic_special():
    c = UnstructureConverter.create_default()
    assert c.convert(Vec2(10, 20)) == Vec2(10, 20)


@dataclass(frozen=True, slots=True, kw_only=True)
class ExampleDataclass:
    name: str
    value: int


def test_convert_dataclass():
    c = UnstructureConverter.create_default()

    assert c.convert(ExampleDataclass(name="test", value=42)) == dict(name="test", value=42)

    list_of = [ExampleDataclass(name="test1", value=1), ExampleDataclass(name="test2", value=2)]
    assert c.convert(list_of) == [
        dict(name="test1", value=1),
        dict(name="test2", value=2),
    ]

    tuple_of = tuple(list_of)
    assert c.convert(tuple_of) == [
        dict(name="test1", value=1),
        dict(name="test2", value=2),
    ]

    set_of = tuple(list_of)
    assert c.convert(set_of) == [
        dict(name="test1", value=1),
        dict(name="test2", value=2),
    ]

    dict_of = {"a": ExampleDataclass(name="test1", value=1), "b": ExampleDataclass(name="test2", value=2)}
    assert c.convert(dict_of) == dict(
        a=dict(name="test1", value=1),
        b=dict(name="test2", value=2),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ExampleNestedDataclass:
    name: str
    child: ExampleDataclass
    list_children: list[ExampleDataclass]
    dict_children: dict[str, ExampleDataclass]


def test_convert_nested_dataclasses():
    c = UnstructureConverter.create_default()

    nested = ExampleNestedDataclass(
        name="parent",
        child=ExampleDataclass(name="child", value=1),
        list_children=[
            ExampleDataclass(name="child1", value=1),
            ExampleDataclass(name="child2", value=2),
        ],
        dict_children=dict(
            a=ExampleDataclass(name="child1", value=1),
            b=ExampleDataclass(name="child2", value=2),
        ),
    )

    assert c.convert(nested) == dict(
        name="parent",
        child=dict(name="child", value=1),
        list_children=[
            dict(name="child1", value=1),
            dict(name="child2", value=2),
        ],
        dict_children=dict(
            a=dict(name="child1", value=1),
            b=dict(name="child2", value=2),
        ),
    )


def test_convert_errors():
    # NOTE: Since this is largely just leveraging loglady's `exception_capture`, there aren't exhaustive test cases.
    c = UnstructureConverter.create_default()
    result = c.convert(ValueError("test error"))

    assert result["type"] == "ValueError"
    assert result["module"] == "builtins"
    assert result["string"] == "test error"


class CustomError(Exception):
    pass


def test_convert_custom_error_hook():
    c = UnstructureConverter.create_default()

    def convert_custom_error(err: CustomError, convert):
        return "custom error"

    c.register_hook(convert_custom_error)

    assert c.convert(CustomError("custom error")) == "custom error"


@dataclass(kw_only=True, unsafe_hash=True)
class CustomDataclassError(Exception):
    message: str
    extra_data: str

    def __post_init__(self):
        self.args = (self.message,)


def test_convert_custom_dataclass_error():
    c = UnstructureConverter.create_default()
    err = CustomDataclassError(message="test error", extra_data="extras")
    result = c.convert(err)

    assert result["type"] == "CustomDataclassError"
    assert result["module"] == __name__
    assert result["string"] == "test error"
    assert result["message"] == "test error"
    assert result["extra_data"] == "extras"


def test_convert_numpy_scalar():
    c = UnstructureConverter.create_default()
    assert c.convert(np.byte(1)) == 1
    assert c.convert(np.short(1)) == 1
    assert c.convert(np.long(1)) == 1
    assert c.convert(np.longlong(1)) == 1
    assert c.convert(np.ubyte(1)) == 1
    assert c.convert(np.ushort(1)) == 1
    assert c.convert(np.ulong(1)) == 1
    assert c.convert(np.ulonglong(1)) == 1
    assert c.convert(np.half(1.234)) == 1.234
    assert c.convert(np.single(1.234)) == 1.234
    assert c.convert(np.double(1.234)) == 1.234
    assert c.convert(np.int_(1)) == 1
    assert c.convert(np.double(1.234)) == 1.234
    assert c.convert(np.bool_(True)) == True  # noqa: E712, FBT003


def test_convert_numpy_array():
    c = UnstructureConverter.create_default()
    array = np.array([1, 2, 3])
    assert c.convert(array) == "array([1, 2, 3])"
