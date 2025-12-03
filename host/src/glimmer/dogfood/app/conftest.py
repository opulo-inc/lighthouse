# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator

import pytest

from glimmer.common import resources
from glimmer.dogfood.framework.application_scenario import ApplicationScenario


# TODO: Should this maybe live in framework?
@pytest.fixture
def scenario() -> Generator[ApplicationScenario]:
    scenario = ApplicationScenario()
    try:
        yield scenario
    finally:
        scenario.shutdown()


@pytest.fixture(scope="function")
def example_data_path(request: pytest.FixtureRequest):
    example_dir = resources.resources_path("example-data", anchor=request.module)

    if not example_dir.exists():
        example_dir.mkdir(parents=True)

    return example_dir
