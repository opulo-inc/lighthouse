# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from .pytest_context import get_context


def test_context():
    # NOTE: conftest.py must include "glimmer.common.testing.pytest_context" for this test to work.
    context = get_context()

    assert context.module.__file__ == __file__
    assert context.function == test_context
    assert context.cls is None
