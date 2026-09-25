# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from .dataclasses_ext import changes, reset_fields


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


def test_changes():
    @dataclass
    class TestClass:
        a: int = 1
        b: str = "default"
        c: float = field(default_factory=lambda: 3.14)
        d: bool = field(default=False)

    obja = TestClass()
    objb = TestClass(a=10, b="test", c=2.71, d=True)

    result = changes(obja, objb)

    assert result["a"] == (1, 10)
    assert result["b"] == ("default", "test")
    assert result["c"] == (3.14, 2.71)
    assert result["d"] == (False, True)

    objc = TestClass(a=10, b="modified", c=2.71, d=True)
    result2 = changes(objb, objc)

    assert "a" not in result2
    assert result2["b"] == ("test", "modified")
    assert "c" not in result2
    assert "d" not in result2
