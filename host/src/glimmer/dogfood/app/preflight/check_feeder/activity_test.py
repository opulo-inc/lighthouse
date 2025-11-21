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
from .model import CheckFeeder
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
def repository() -> RepositoryStub:
    return RepositoryStub()


@pytest.fixture
def service_factory(provider: ProviderStub, repository: RepositoryStub) -> ServiceFactory:
    def service_factory(feeder: Feeder):
        check_feeder = CheckFeeder(feeder=feeder)
        repository.check_feeder_ = check_feeder
        service = CheckFeederService(
            provider=provider,
            repository=repository,
        )
        return service

    return service_factory


type ServiceFactory = Callable[[Feeder], CheckFeederService]


def create_activity_scenario(service: CheckFeederService):
    scenario = ApplicationScenario()
    activity = scenario.launch(CheckFeederActivity(service=service))
    return activity


def test_basics(feeder: Feeder, service_factory: ServiceFactory):
    service = service_factory(feeder)
    activity = create_activity_scenario(service)

    state = activity.state()

    assert state.feeder.name == feeder.name


def test_common_workflow(
    feeder: Feeder, provider: ProviderStub, repository: RepositoryStub, service_factory: ServiceFactory
):
    # Tests the common workflow of checking presence, assigning pick location, and confirming.
    service = service_factory(feeder)
    activity = create_activity_scenario(service)

    state = activity.state()
    assert state.feeder.state == "not_present", "should have immediately tried to check presence and come back empty"
    assert feeder.is_initialized is False

    # activity.save_encoded_state("not-present.json")

    # The operator attached the feeder and clicks "check presence" again...
    provider.is_feeder_present_ = True
    activity.actions.check_presence()

    state = activity.state()
    assert state.feeder.state == "present", "should now see the feeder as present"
    assert feeder.is_initialized is True

    # activity.save_encoded_state("present.json")

    # The operator is ready to check the pick location...
    activity.actions.check_pick_xyz()

    state = activity.state()
    assert state.feeder.state == "checking_pick_xyz", "should now be waiting for the operator to confirm pick xyz"
    assert len(provider.robot_.history_) == 1, "should have made one move towards to the pick location"

    # activity.save_encoded_state("checking-pick-xyz.json")

    # The operator adjusts the pick location...
    activity.actions.adjust_pick_xyz((1, 2, 3))

    state = activity.state()
    assert state.feeder.state == "checking_pick_xyz", "should still be at checking pick xyz"
    assert len(provider.robot_.history_) == 2, "should have made another move"
    assert provider.robot_.position_ == (1, 2, 3), "should have moved to the provided position"

    # The operator confirms the pick location...
    activity.actions.confirm_pick_xyz()

    # activity.save_encoded_state("done.json")

    state = activity.state()
    assert state.feeder.state == "done", "should be done"
    assert feeder.is_initialized is True
    assert feeder.is_confirmed is True
    assert feeder.is_ready_for_flight is True
    assert feeder.pick_xyz == (1, 2, 3)
    assert repository.save_count_ == 1, "should have saved the feeder on done"


def test_already_present(feeder: Feeder, provider: ProviderStub, service_factory: ServiceFactory):
    feeder.is_initialized = True

    service = service_factory(feeder)

    assert service.check_feeder.state == "present"

    # NOTE: Even though it's "present" going in, it'll still recheck it just to be sure.
    provider.is_feeder_present_ = True

    service = service_factory(feeder)

    activity = create_activity_scenario(service)

    state = activity.state()

    assert state.feeder.state == "present", "should be present since the feeder is already initialized"

    # activity.save_encoded_state("example-state.json")


def test_already_ready_and_skip(feeder: Feeder, repository: RepositoryStub, service_factory: ServiceFactory):
    feeder.is_initialized = True
    feeder.is_confirmed = True
    feeder.pick_xyz = Vec3(1, 2, 3)
    assert feeder.is_ready_for_flight is True

    service = service_factory(feeder)

    assert service.check_feeder.state == "ready"

    activity = create_activity_scenario(service)

    state = activity.state()

    assert state.feeder.state == "ready", "should be ready since the feeder is already confirmed"
    assert state.feeder.is_optional is True

    # activity.save_encoded_state("ready.json")

    activity.actions.skip()

    state = activity.state()

    assert state.feeder.state == "done"
    assert feeder.is_initialized is True
    assert feeder.is_confirmed is True
    assert feeder.is_ready_for_flight is True
    assert repository.save_count_ == 1, "should have still saved the feeder on skip"
