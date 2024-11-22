# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Provides information about PyTest's execution to helper functions."""

from __future__ import annotations

import contextvars
import importlib.resources
from collections.abc import Callable
from dataclasses import dataclass
from types import ModuleType

import pytest


def get_context() -> PyTestContext:
    """Get the current PyTest module, class, and function."""
    return _ctx.get()


@dataclass(slots=True)
class PyTestContext:
    module: ModuleType
    function: Callable
    cls: type | None


_ctx = contextvars.ContextVar[PyTestContext]("pytest_context")


@pytest.fixture(scope="function", autouse=True)  # noqa: PT003
def _add_context(request: pytest.FixtureRequest):  # type: ignore
    print("files", importlib.resources.files(request.module))
    token = _ctx.set(
        PyTestContext(
            module=request.module,
            function=request.function,
            cls=request.cls,
        )
    )
    yield
    _ctx.reset(token)
