# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable, Generator
from pathlib import Path
from unittest import mock

import pytest

import glimmer.dogfood.app.job
from glimmer.common import resources
from glimmer.common.geometry import Vec3
from glimmer.common.itertools_ext import first
from glimmer.dogfood.app.job import Feeder, Job
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckFeederActivity
from .machine_service import MachineServiceStub
from .model import CheckFeeder
from .service import CheckFeederService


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
def machine() -> MachineServiceStub:
    return MachineServiceStub()


@pytest.fixture
def service_factory(machine: MachineServiceStub) -> ServiceFactory:
    def service_factory(feeder: Feeder):
        check = CheckFeeder(feeder=feeder)
        service = CheckFeederService(check=check, machine=machine)
        return service

    return service_factory


type ServiceFactory = Callable[[Feeder], CheckFeederService]


@pytest.fixture
def scenario() -> Generator[ApplicationScenario]:
    scenario = ApplicationScenario()

    try:
        yield scenario
    finally:
        scenario.shutdown()


def test_basics(
    feeder: Feeder,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
):
    service = service_factory(feeder)
    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.check.name == feeder.name


def test_common_workflow(
    feeder: Feeder,
    machine: MachineServiceStub,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Tests the common workflow of checking presence, assigning pick location, and confirming.
    service = service_factory(feeder)
    on_service_complete = mock.Mock()
    service.on_complete.add_listener(on_service_complete)

    activity = scenario.launch(CheckFeederActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.check.state == "not_present", "should have immediately tried to check presence and come back empty"
    assert feeder.is_initialized is False

    # The operator attached the feeder and clicks "check presence" again...
    machine.is_feeder_present_ = True
    activity.actions.check_presence()

    state = activity.state()
    assert state.check.state == "present", "should now see the feeder as present"
    assert feeder.is_initialized is True

    # The operator is ready to check the pick location...
    activity.actions.check_pick_xyz()

    state = activity.state()
    assert state.check.state == "checking_pick_xyz", "should now be waiting for the operator to confirm pick xyz"
    assert len(machine.robot_.history_) == 1, "should have made one move towards to the pick location"

    # The operator adjusts the pick location...
    activity.actions.adjust_pick_xyz((1, 2, 3))

    state = activity.state()
    assert state.check.state == "checking_pick_xyz", "should still be at checking pick xyz"
    assert len(machine.robot_.history_) == 2, "should have made another move"
    assert machine.robot_.position_ == (1, 2, 3), "should have moved to the provided position"

    # The operator confirms the pick location...
    activity.actions.confirm_pick_xyz()

    state = activity.state()
    assert state.check.state == "done", "should be done"
    assert feeder.is_initialized is True
    assert feeder.is_confirmed is True
    assert feeder.is_ready_for_flight is True
    assert feeder.pick_xyz == (1, 2, 3)

    assert on_service_complete.call_count == 1, "should have saved the feeder on done"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.check.state):
        scenario.encode_and_save(state, example_data_path / f"{state.check.state}.json")


def test_already_present(
    feeder: Feeder,
    machine: MachineServiceStub,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    feeder.is_initialized = True

    service = service_factory(feeder)

    assert service.check.state == "present"

    # NOTE: Even though it's "present" going in, it'll still recheck it just to be sure.
    machine.is_feeder_present_ = True

    service = service_factory(feeder)

    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.check.state == "present", "should be present since the feeder is already initialized"

    activity.save_encoded_state(example_data_path / "already_present.json")


def test_already_ready_and_skip(
    feeder: Feeder,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    feeder.is_initialized = True
    feeder.is_confirmed = True
    feeder.pick_xyz = Vec3(1, 2, 3)
    assert feeder.is_ready_for_flight is True

    service = service_factory(feeder)
    on_service_complete = mock.Mock()
    service.on_complete.add_listener(on_service_complete)

    assert service.check.state == "ready"

    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.check.state == "ready", "should be ready since the feeder is already confirmed"
    assert state.check.is_optional is True

    activity.save_encoded_state(example_data_path / "already_ready.json")

    activity.actions.skip()

    state = activity.state()

    assert state.check.state == "done"
    assert feeder.is_initialized is True
    assert feeder.is_confirmed is True
    assert feeder.is_ready_for_flight is True

    assert on_service_complete.call_count == 1, "should have still saved the feeder on skip"
