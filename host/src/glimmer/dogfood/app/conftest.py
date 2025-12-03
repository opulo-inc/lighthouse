# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common import resources


@pytest.fixture(scope="function")
def example_data_path(request: pytest.FixtureRequest):
    node = request.node

    assert isinstance(node, pytest.Item)

    example_dir = resources.resources_path("example-data", anchor=request.module)

    if not example_dir.exists():
        example_dir.mkdir(parents=True)

    return example_dir
