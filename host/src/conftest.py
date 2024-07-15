# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import loglady.testing
import pytest

# import logging so that configure() gets called.
import glimmer.common.logging  # noqa: F401 # pyright: ignore[reportUnusedImport]


@pytest.fixture(scope="session", autouse=True)
def _configure_logging():  # pyright: ignore[reportUnusedFunction]
    _ = loglady.testing.configure_for_tests()


pytest_plugins = [
    "glimmer.simulator.fixtures",
]
