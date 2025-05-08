# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""A fixture that gathers callables during test execution and calls them if the test fails.

Useful for doing things like saving images and temporary files for failure analysis.
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Generator
from dataclasses import dataclass, field
from typing import Any

import pytest

from .pytest_fixture_report import get_call_report


@dataclass(slots=True)
class OnFailFixture:
    callbacks: list[Callable] = field(default_factory=list)

    def add[**P](self, fn: Callable[P, Any], *args: P.args, **kwargs: P.kwargs):
        self.callbacks.append(functools.partial(fn, *args, **kwargs))

    __call__ = add

    def run_callbacks(self):
        for fn in self.callbacks:
            fn()


@pytest.fixture(scope="function")
def onfail(request: pytest.FixtureRequest) -> Generator[OnFailFixture]:
    fixture = OnFailFixture()

    yield fixture

    report = get_call_report(request)

    if report is not None and report.outcome == "failed":
        fixture.run_callbacks()
