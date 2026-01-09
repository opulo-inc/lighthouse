# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood2.app import job
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, CurrentFeederRPC, FeedersRPC
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def feeders(example_job_repository: job.RepositoryStub) -> list[job.Feeder]:
    return list(example_job_repository.get().feeders_for_preflight)


@pytest.fixture
def repository(example_job_repository: job.RepositoryStub) -> CheckRepositoryStub:
    return CheckRepositoryStub(
        value=model.Check.create(
            feeders=example_job_repository.get().feeders_for_preflight,
        )
    )


@pytest.fixture
def create_service(machine: IMachine, repository: CheckRepositoryStub, example_job_repository) -> Callable[[], Service]:
    def factory():
        return Service(
            machine=machine,
            repository=repository,
            job=example_job_repository,
        )

    return factory


@pytest.fixture
def controller(create_service) -> FeedersRPC:
    return FeedersRPC(create_service=create_service)


@pytest.fixture
def feeder_controller(create_service) -> CurrentFeederRPC:
    return CurrentFeederRPC(create_service=create_service)


def test_get(controller: FeedersRPC):
    response = controller.get()

    assert isinstance(response, Check)
    assert response.state == "initial"
    assert response.current_feeder is None
    assert len(response.feeders) == 3
    assert response.is_optional is False


def test_check_all_flow(
    controller: FeedersRPC,
    feeder_controller: CurrentFeederRPC,
    machine: IMachine,
    example_job_repository: job.RepositoryStub,
):
    # Start presence check
    controller.start()

    check = controller.get()

    assert check.state == "checking_feeders", "should have advanced through to checking the first feeder"
    assert check.current_feeder == "photon:1", "should be checking the first feeder"
    assert all(feeder.is_present is False for feeder in check.feeders), "no feeders should be marked present yet"
    assert all(feeder.is_optional is False for feeder in check.feeders), "all feeders should be required"

    assert pstub.method(machine.initialize_feeders).was_called is True, (
        "should've invoked machine to initialize feeders"
    )

    feeder_names = [feeder.name for feeder in check.feeders]

    for n, expected_name in enumerate(feeder_names):
        feeder = feeder_controller.get()
        assert feeder.name == expected_name
        assert feeder.state == "initial"

        pstub.method(machine.check_feeder_presence).return_value = True

        feeder_controller.check_presence()

        feeder = feeder_controller.get()
        assert feeder.state == "present"
        assert feeder.is_present is True, "feeder should be marked present after presence check"

        feeder_controller.check_pick_position()

        feeder = feeder_controller.get()
        assert feeder.state == "checking_pick_position"

        feeder_controller.adjust_pick_position(Vec3(n, n * 2, n * 3))
        feeder_controller.confirm_pick_position()

        # NOTE: Can't check the done state since current_feeder will have advanced.

        assert example_job_repository.save_count_ == n + 1, (
            "job repository should be saved after each feeder confirmation"
        )

    # All feeders should now be done.
    check = controller.get()
    assert check.state == "ready", "should be in ready state after all feeders are done"
    assert check.current_feeder is None, "there should be no current feeder after all are done"
    assert check.is_all_feeders_done is True, "all feeders should be marked done"

    # Trying to get an individual feeder should now raise an error.
    with pytest.raises(RuntimeError):
        feeder_controller.get()

    controller.confirm()

    check = controller.get()
    assert check.state == "done", "check should be done after confirmation"
    assert check.outcome == "completed"


@pytest.fixture
def confirmed_feeders(
    feeders: list[job.Feeder],
    machine: IMachine,
):
    feeder_names = [feeder.name for feeder in feeders]
    pstub.method(machine.initialize_feeders).return_value = feeder_names

    for feeder in feeders:
        feeder.is_initialized = True
        feeder.is_confirmed = True

    return feeders


def test_skip_all_flow(
    controller: FeedersRPC,
    confirmed_feeders: list[job.Feeder],
):
    controller.start()

    check = controller.get()
    assert check.state == "ready", (
        "should skip directly to ready state if all feeders are present and have pick positions"
    )
    assert check.current_feeder is None, "should not have an active feeder when ready"

    controller.skip()

    check = controller.get()
    assert check.state == "done", "check should be done after skipping"
    assert check.outcome == "skipped"
    assert check.current_feeder is None, "should not have an active feeder after skipping"


def test_optional_skip_individual_flow(
    controller: FeedersRPC,
    feeder_controller: CurrentFeederRPC,
    confirmed_feeders: list[job.Feeder],
):
    controller.start()

    check = controller.get()
    assert check.state == "ready"

    controller.start_checking()

    check = controller.get()
    assert check.state == "checking_feeders"
    assert check.current_feeder == "photon:1"

    # Skip all three feeders individually.
    for name in (feeder.name for feeder in confirmed_feeders):
        feeder = feeder_controller.get()
        assert feeder.name == name

        feeder_controller.skip()

    check = controller.get()
    assert check.state == "ready", "should be back in ready state after skipping all feeders"
    assert check.current_feeder is None, "should not have an active feeder when ready"

    controller.confirm()
    check = controller.get()
    assert check.state == "done", "check should be done after confirming"
    assert check.outcome == "completed", "should be completed as long as the whole check wasn't skipped"
