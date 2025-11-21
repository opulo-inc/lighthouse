# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import XYZRobotStub
from glimmer.dogfood.app.job import Job
from glimmer.dogfood.app.job import RepositoryStub as JobRepositoryStub
from glimmer.dogfood.app.job import TOMLRepository as JobTOMLRepository
from glimmer.dogfood.app.preflight.check_feeder.activity import CheckFeederActivity
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.dogfood.framework.state_recorder import StateRecorder

from .activity import CheckFeedersActivity
from .model import CheckFeeders
from .provider import IProvider
from .repository import RepositoryStub
from .service import CheckFeedersService


@dataclass
class ProviderStub(IProvider):
    present_feeders_: list[str] = field(default_factory=list)
    robot_: XYZRobotStub = field(init=False, default_factory=XYZRobotStub)

    @override
    def initialize_feeders(self):
        return self.present_feeders_

    @override
    def fallback_feeder_pick_xyz(self) -> Vec3:
        return Vec3()

    @override
    def create_feeder_pick_xyz_robot(self, nozzle):
        return self.robot_

    @override
    def check_feeder_presence(self, feeder):
        return feeder in self.present_feeders_


@pytest.fixture
def job_repository() -> JobRepositoryStub:
    return JobRepositoryStub.create(
        JobTOMLRepository.create_and_load(
            resources.path("configs/ring-light-two/job.toml"),
        )
    )


@pytest.fixture
def job(job_repository: JobRepositoryStub) -> Job:
    return job_repository.get()


@pytest.fixture
def provider() -> ProviderStub:
    return ProviderStub()


@pytest.fixture
def repository() -> RepositoryStub:
    return RepositoryStub()


@pytest.fixture
def service_factory(job: Job, provider: ProviderStub, repository: RepositoryStub) -> ServiceFactory:
    def service_factory():
        check_feeders = CheckFeeders.create_from_feeders(job.feeders.values())
        repository.check_feeders_ = check_feeders
        service = CheckFeedersService(
            provider=provider,
            repository=repository,
        )
        return service

    return service_factory


type ServiceFactory = Callable[[], CheckFeedersService]


def test_basics(service_factory: ServiceFactory):
    service = service_factory()

    scenario = ApplicationScenario()
    activity = scenario.launch(CheckFeedersActivity(service=service))

    state = activity.state()

    assert state.state == "checking", "should have advanced to checking the first feeder"


def test_check_all_workflow(service_factory: ServiceFactory, provider: ProviderStub):
    # Tests the workflow where the operator needs to check every feeder - no feeders are present when starting.
    service = service_factory()

    scenario = ApplicationScenario()
    activity = scenario.launch(CheckFeedersActivity(service=service), step=False)
    recorder = StateRecorder(activity)
    scenario.step_until_idle()

    # Should automatically advance through preparing and into checking.
    assert recorder.unique_history_of("state") == ("initial", "preparing", "checking")
    # scenario.encode_and_save(recorder.where("state", "preparing"), "preparing.json")

    state = activity.state()

    assert state.state == "checking", "should have advanced to checking the first feeder"
    assert all(check.is_optional is False for check in state.checks), "all checks should be required"
    assert all(check.is_present is False for check in state.checks), "all feeders should be non-present"

    # activity.save_encoded_state("checking.json")

    for n in range(len(state.checks)):
        # It should have launched a CheckFeederActivity for the the feeder
        check_activity = scenario.activity(CheckFeederActivity)

        assert check_activity.state().feeder.state == "not_present", "should not be present to start"

        provider.present_feeders_.append(service.check_feeders.checks[n].name)

        check_activity.actions.check_presence()
        assert check_activity.state().feeder.state == "present", "should be present now that it's been added"

        check_activity.actions.check_pick_xyz()
        assert check_activity.state().feeder.state == "checking_pick_xyz"

        check_activity.actions.adjust_pick_xyz((n, n * 2, n * 3))
        check_activity.actions.confirm_pick_xyz()

        state = check_activity.state()
        assert state.feeder.state == "done"
        assert state.feeder.is_confirmed is True
        assert state.feeder.pick_xyz == (n, n * 2, n * 3)

        assert check_activity.is_current is False, "should have popped the check feeder activity"

    # At this point all feeders have been checked and everything should be ready

    state = activity.state()

    assert state.state == "ready", "should be ready, pending operator confirmation"
    assert state.is_all_checks_done is True, "should have all checks done"
    assert state.is_ready_for_flight is True, "should be ready for flight"
    assert state.current_check is None, "should not have an active check when done"

    # activity.save_encoded_state("ready.json")

    activity.actions.confirm()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_skipped is False

    assert not activity.is_current, "should have popped itself off the stack"


def test_skip_entire_workflow(
    service_factory: ServiceFactory,
    job: Job,
    provider: ProviderStub,
):
    # Tests the workflow where all feeders have been previously confirmed, so the whole step can be skipped. This
    # should work even if feeder presence hasn't been checked.
    for feeder in job.feeders.values():
        feeder.is_enabled = True
        feeder.is_confirmed = True
        provider.present_feeders_.append(feeder.name)

    service = service_factory()

    scenario = ApplicationScenario()
    activity = scenario.launch(CheckFeedersActivity(service=service))

    state = activity.state()

    assert state.state == "ready", "should have moved straight to the ready state since all feeders are good to go"
    assert state.is_optional is True, "should be optional"
    assert all(check.is_optional for check in state.checks), "all checks should be optional"
    assert state.is_all_checks_done is False, "all checks shouldn't be done"
    assert state.is_ready_for_flight is True, "...but they should all be ready for flight"
    assert state.current_check is None, "should not have an active check"

    # activity.save_encoded_state("ready-optional.json")

    activity.actions.skip()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_skipped is True

    assert not activity.is_current, "should have popped itself off the stack"
