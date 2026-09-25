# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol, runtime_checkable

import pytest

from . import protocol_stub


@runtime_checkable
class ExampleProtocol(Protocol):
    property_a: str
    property_b: int = 3

    def method_a(self) -> str: ...

    def method_b(self, arg1: str, *, kwarg1: str): ...


def test_unstubbed():
    example = protocol_stub.create(ExampleProtocol)

    assert isinstance(example, ExampleProtocol)

    assert example.property_a == protocol_stub.UNSTUBBED, "should set attributes that have no default to unstubbed"
    assert example.property_b == 3, "should set attributes with defaults to the actual default"

    with pytest.raises(protocol_stub.StubNotImplementedError):
        example.method_a()


def test_method():
    example = protocol_stub.create(ExampleProtocol)

    # With simple return value
    m_a = protocol_stub.method(example.method_a)
    m_a.return_value = "42"

    assert example.method_a() == "42"

    assert m_a.was_called
    assert m_a.call_count == 1
    assert m_a.last_call == ()

    # With exception side effect
    m_a.side_effect = ValueError("oops")

    with pytest.raises(ValueError, match="oops"):
        example.method_a()

    # With iterable side effect
    m_a.side_effect = ("a", "b")
    assert example.method_a() == "a"
    assert example.method_a() == "b"

    # Calling it again should cause a stopiteration
    with pytest.raises(StopIteration):
        example.method_a()

    # Setting the return value should clear the side effect
    m_a.return_value = "meep"
    assert example.method_a() == "meep"

    # Test matching args
    m_b = protocol_stub.method(example.method_b)
    m_b.return_value = None

    assert example.method_b("a", kwarg1="b") is None

    assert m_b.was_called
    assert m_b.call_count == 1
    assert m_b.last_call == (("a",), dict(kwarg1="b"))


def test_callable():

    @runtime_checkable
    class CallableProtocol(Protocol):
        def __call__(self, arg1: str) -> str: ...

    stub = protocol_stub.create(CallableProtocol)

    with pytest.raises(protocol_stub.StubNotImplementedError):
        stub("test")

    # Now set a return value and ensure it works
    protocol_stub.method(stub).return_value = "success"
    assert stub("test") == "success"
