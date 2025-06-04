# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from .dataclasses_ext import fields_with_type_hints, reset_fields


def test_reset_fields():
    @dataclass
    class TestClass:
        a: int = 1
        b: str = "default"
        c: float = field(default_factory=lambda: 3.14)
        d: bool = field(default=False)

    obj = TestClass(a=10, b="test", c=2.71, d=True)
    reset_fields(obj, exclude=["b"])

    assert obj.a == 1, "should reset field to default"
    assert obj.b == "test", "should not reset field because it is excluded"
    assert obj.c == 3.14, "should reset field when using field(default_factory=...)"
    assert obj.d is False, "should reset field when using field(default=...)"


def test_fields_with_type_hints():
    @dataclass
    class TestClass:
        a: int
        b: str
        c: list[int]
        d: "float"  # noqa: UP037
        e: "list[int]"  # noqa: UP037
        f: list["int"]  # noqa: UP037

    fields = fields_with_type_hints(TestClass)

    assert fields["a"].type is int
    assert fields["b"].type is str
    assert fields["c"].type == list[int]
    assert fields["d"].type is float, "should resolve forward reference"
    assert fields["e"].type == list[int], "should resolve compound forward reference"
    assert fields["f"].type == list[int], "should resolve nested forward reference"
