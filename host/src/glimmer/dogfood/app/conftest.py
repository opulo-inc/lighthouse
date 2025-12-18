# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common import resources
from glimmer.dogfood.app.common.image_publisher import IImagePublisher
from glimmer.dogfood.framework.application_scenario import ApplicationScenario

from . import job as _job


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


@pytest.fixture
def ring_light_two_job_repository() -> _job.RepositoryStub:
    return _job.RepositoryStub.create(
        _job.TOMLRepository.create_and_load(
            resources.path("configs/ring-light-two/job.toml"),
        )
    )


@pytest.fixture
def ring_light_two_job(ring_light_two_job_repository: _job.RepositoryStub) -> _job.Job:
    return ring_light_two_job_repository.get()


@pytest.fixture
def job_repository(ring_light_two_job_repository) -> _job.RepositoryStub:
    return ring_light_two_job_repository


@pytest.fixture
def job(job_repository) -> _job.Job:
    return job_repository.get()


@pytest.fixture
def image_publisher() -> IImagePublisher:
    publisher = pstub.create(IImagePublisher)
    pstub.method(publisher.publish_image).side_effect = lambda i: "/static/images/color-bars-eye.svg" if i else None
    return publisher
