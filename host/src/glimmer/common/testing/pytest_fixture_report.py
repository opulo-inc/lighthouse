# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""A plugin that allows fixtures to check the result of a test.

References:
- https://docs.pytest.org/en/latest/example/simple.html#making-test-result-information-available-in-fixtures
"""

from __future__ import annotations

from typing import Literal, cast

import pytest

type ReportPhase = Literal["setup", "call", "teardown"]
type Reports = dict[ReportPhase, pytest.TestReport]

_REPORTS_KEY = pytest.StashKey[dict[ReportPhase, pytest.TestReport]]()


def stash_report(stash: pytest.Stash, report: pytest.TestReport):
    when = cast(ReportPhase, report.when)
    stash.setdefault(_REPORTS_KEY, {})[when] = report


def get_reports(request: pytest.FixtureRequest) -> Reports:
    return request.node.stash.get(_REPORTS_KEY, {})


def get_call_report(request: pytest.FixtureRequest) -> pytest.TestReport | None:
    return get_reports(request).get("call")


def get_setup_report(request: pytest.FixtureRequest) -> pytest.TestReport | None:
    return get_reports(request).get("setup")


def get_teardown_report(request: pytest.FixtureRequest) -> pytest.TestReport | None:
    return get_reports(request).get("teardown")
