# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from .pytest_context import add_function_context
from .pytest_fixture_report import stash_report
from .pytest_onfail import onfail
from .pytest_time_stub import time_stub

__all__ = ["add_function_context", "onfail", "time_stub"]


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    # execute all other hooks to obtain the report object
    report: pytest.TestReport = yield
    # store test results for each phase of a call, which can be "setup", "call", "teardown"
    stash_report(item.stash, report)
    return report
