# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common import resources

from . import job


@pytest.fixture(scope="function")
def generated_output_path(request: pytest.FixtureRequest):
    example_dir = resources.resources_path("generated", anchor=request.module)

    if not example_dir.exists():
        example_dir.mkdir(parents=True)

    return example_dir


@pytest.fixture
def example_job_repository() -> job.RepositoryStub:
    source = job.Repository(resources.path("configs/ring-light-two"))
    source.load()

    return job.RepositoryStub(
        job_=source.get(),
    )
