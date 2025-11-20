# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import override

import pytest

import glimmer.dogfood.app.job
from glimmer.common import resources
from glimmer.common.geometry import Vec3
from glimmer.common.itertools_ext import first
from glimmer.dogfood.app.common.jogger import IRobotXYZ, XYZRobotStub
from glimmer.dogfood.app.job import Feeder, Job
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckFeederActivity
from .models import CheckFeeder
from .provider import IProvider
from .repository import RepositoryStub
from .service import CheckFeederService


@dataclass
class ProviderStub(IProvider):
    is_feeder_present_: bool = False
    robot_: XYZRobotStub = field(init=False, default_factory=XYZRobotStub)

    @override
    def fallback_feeder_pick_xyz(self) -> Vec3:
        return Vec3()

    @override
    def create_feeder_pick_xyz_robot(self, nozzle: str) -> IRobotXYZ:
        return self.robot_

    @override
    def check_feeder_presence(self, feeder: str) -> bool:
        return self.is_feeder_present_


@pytest.fixture
def job_repository() -> glimmer.dogfood.app.job.RepositoryStub:
    return glimmer.dogfood.app.job.RepositoryStub.create(
        glimmer.dogfood.app.job.TOMLRepository.create_and_load(
            resources.path("configs/ring-light-two/job.toml"),
        )
    )


@pytest.fixture
def job(job_repository: glimmer.dogfood.app.job.RepositoryStub) -> Job:
    return job_repository.get()


@pytest.fixture
def feeder(job: Job) -> Feeder:
    return first(job.feeders.values())


@pytest.fixture
def provider() -> ProviderStub:
    return ProviderStub()


@pytest.fixture
def service_factory(provider: ProviderStub) -> ServiceFactory:
    def service_factory(feeder: Feeder):
        check_feeder = CheckFeeder(feeder=feeder)
        repository = RepositoryStub(check_feeder)
        service = CheckFeederService(
            provider=provider,
            repository=repository,
        )
        return service

    return service_factory


type ServiceFactory = Callable[[Feeder], CheckFeederService]


def test_basics(feeder: Feeder, service_factory: ServiceFactory):
    service = service_factory(feeder)

    scenario = ApplicationScenario()
    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.feeder.name == feeder.name
    assert state.feeder.state == "not_present", "should have immediately tried to check presence and come back empty"

    # activity.save_encoded_state("example-state.json")


def test_already_present(feeder: Feeder, provider: ProviderStub, service_factory: ServiceFactory):
    feeder.is_initialized = True

    service = service_factory(feeder)

    assert service.check_feeder.state == "present"

    # NOTE: Even though it's "present" going in, it'll still recheck it just to be sure.
    provider.is_feeder_present_ = True

    service = service_factory(feeder)

    scenario = ApplicationScenario()
    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.feeder.state == "present", "should be present since the feeder is already initialized"

    # activity.save_encoded_state("example-state.json")


def test_already_ready(feeder: Feeder, provider: ProviderStub, service_factory: ServiceFactory):
    feeder.is_initialized = True
    feeder.is_confirmed = True
    feeder.pick_xyz = Vec3(1, 2, 3)
    assert feeder.is_ready_for_flight is True

    service = service_factory(feeder)

    assert service.check_feeder.state == "ready"

    scenario = ApplicationScenario()
    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.feeder.state == "ready", "should be ready since the feeder is already confirmed"
    assert state.feeder.is_optional is True

    # activity.save_encoded_state("example-state.json")
