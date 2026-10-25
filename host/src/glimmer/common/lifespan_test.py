# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# ruff: noqa: PT012, SIM117

from __future__ import annotations

from asyncio import CancelledError
from dataclasses import dataclass, field
from typing import Any

import pytest

from . import lifespan


@dataclass
class ContextManagerStub:
    enter_exception: Exception | None = None
    exit_exception: Exception | None = None
    enter_count: int = 0
    exit_count: int = 0
    exit_values: list[Any] = field(default_factory=list)

    def __enter__(self):
        self.enter_count += 1
        if self.enter_exception:
            raise self.enter_exception
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.exit_count += 1
        self.exit_values.append((exc_type, exc_value, traceback))
        if self.exit_exception:
            raise self.exit_exception


def test_stack_no_exceptions():
    cm1 = ContextManagerStub()
    cm2 = ContextManagerStub()

    stack = lifespan.Stack()

    with stack:
        stack.enter(cm1)
        stack.enter(cm2)

        assert cm1.enter_count == 1
        assert cm2.enter_count == 1

    assert cm1.exit_count == 1
    assert cm1.exit_values == [(None, None, None)]
    assert cm2.exit_count == 1
    assert cm2.exit_values == [(None, None, None)]


def test_stack_exit_exceptions():
    cm1 = ContextManagerStub(
        exit_exception=RuntimeError("first"),
    )
    cm2 = ContextManagerStub(
        exit_exception=ValueError("second"),
    )

    stack = lifespan.Stack()

    with pytest.raises(ExceptionGroup) as exc_info:
        with stack:
            stack.enter(cm1)
            stack.enter(cm2)

            assert cm1.enter_count == 1
            assert cm2.enter_count == 1

    exceptions = exc_info.value.exceptions
    # NOTE: The exceptions will be in reverse order since they are raised during exit in LIFO order.
    assert [e.args[0] for e in exceptions] == ["second", "first"]

    # All other teardown should have completed.
    assert cm1.exit_count == 1
    # NOTE: Exit values should not be propagated when an exception occurs during exit, which is intentionally different
    # from contextlib.ExitStack behavior.
    assert cm1.exit_values == [(None, None, None)]
    assert cm2.exit_count == 1
    assert cm2.exit_values == [(None, None, None)]


def test_stack_exit_exception_in_context():
    cm1 = ContextManagerStub()
    cm2 = ContextManagerStub()

    stack = lifespan.Stack()

    with pytest.raises(ExceptionGroup) as exc_info:
        with stack:
            stack.enter(cm1)
            stack.enter(cm2)
            raise ValueError("from context")

    # The inner exception should still be wrapped in an exception group.
    exceptions = exc_info.value.exceptions
    assert [e.args[0] for e in exceptions] == ["from context"]


def test_stack_exit_exception_in_context_and_exit():
    cm1 = ContextManagerStub(exit_exception=RuntimeError("first"))
    cm2 = ContextManagerStub()

    stack = lifespan.Stack()

    with pytest.raises(ExceptionGroup) as exc_info:
        with stack:
            stack.enter(cm1)
            stack.enter(cm2)
            raise ValueError("from context")

    # Both the inner exception and the exit exception should be present.
    exceptions = exc_info.value.exceptions
    assert [e.args[0] for e in exceptions] == ["from context", "first"]


def test_stack_enter_exception():
    cm1 = ContextManagerStub()
    cm2 = ContextManagerStub(enter_exception=RuntimeError("enter second"))

    stack = lifespan.Stack()

    with pytest.raises(ExceptionGroup) as exc_info:
        with stack:
            stack.enter(cm1)
            stack.enter(cm2)
            pytest.fail("should not reach this point")

    exceptions = exc_info.value.exceptions
    assert [e.args[0] for e in exceptions] == ["enter second"]

    # The first context manager should still have been entered and exited completely.
    assert cm1.enter_count == 1
    assert cm1.exit_count == 1


def test_stack_exit_base_exception_in_context():
    # Checks that a BaseException (CancelledError) raised in the context is correctly wrapped in a BaseExceptionGroup.
    cm1 = ContextManagerStub()
    cm2 = ContextManagerStub()

    stack = lifespan.Stack()

    with pytest.raises(BaseExceptionGroup) as exc_info:
        with stack:
            stack.enter(cm1)
            stack.enter(cm2)
            raise CancelledError("from context")

    exceptions = exc_info.value.exceptions
    assert [e.args[0] for e in exceptions] == ["from context"]
