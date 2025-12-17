# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.dogfood.app.job import Job
from glimmer.dogfood.app.job.models import Feeder
from glimmer.dogfood.app.preflight.check_feeder.activity import CheckFeederActivity
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckFeedersActivity
from .machine_service import IMachineService, create_machine_service_stub
from .service import CheckFeedersService


@pytest.fixture
def machine() -> IMachineService:
    return create_machine_service_stub()


@pytest.fixture
def service_factory(job: Job, machine: IMachineService) -> ServiceFactory:
    def service_factory():
        service = CheckFeedersService.create(
            feeders=job.feeders.values(),
            machine=machine,
        )
        return service

    return service_factory


type ServiceFactory = Callable[[], CheckFeedersService]


def test_basics(service_factory: ServiceFactory, scenario: ApplicationScenario):
    service = service_factory()

    activity = scenario.launch(CheckFeedersActivity(service=service))

    state = activity.state()

    assert state.state == "checking_feeders", "should have advanced to checking the first feeder"


def test_check_all_workflow(
    service_factory: ServiceFactory,
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Tests the workflow where the operator needs to check every feeder - no feeders are present when starting.
    service = service_factory()

    activity = scenario.launch(CheckFeedersActivity(service=service), enable_recorder=True)

    # Should automatically advance through preparing and into checking.
    assert activity.recorder().unique_history_of("state") == ("initial", "preparing", "checking_feeders")

    state = activity.state()

    assert state.state == "checking_feeders", "should have advanced to checking the first feeder"
    assert all(check.is_optional is False for check in state.check_feeders), "all checks should be required"
    assert all(check.is_present is False for check in state.check_feeders), "all feeders should be non-present"

    for n in range(len(state.check_feeders)):
        # It should have launched a CheckFeederActivity for the the feeder
        check_activity = scenario.activity(CheckFeederActivity)

        state = check_activity.state()
        assert state.state == "not_present", "should not be present to start"

        pstub.method(machine.check_feeder_presence).side_effect = functools.partial(
            lambda name, *, feeder: name == feeder, state.name
        )

        check_activity.actions.check_presence()
        assert check_activity.state().state == "present", "should be present now that it's been added"

        check_activity.actions.check_pick_position()
        assert check_activity.state().state == "checking_pick_position"

        check_activity.actions.adjust_pick_position((n, n * 2, n * 3))
        check_activity.actions.confirm_pick_position()

        state = check_activity.state()
        assert state.state == "done"
        assert state.is_confirmed is True
        assert state.pick_position == (n, n * 2, n * 3)

        assert check_activity.is_current is False, "should have popped the check feeder activity"

    # At this point all feeders have been checked and everything should be ready

    state = activity.state()

    assert state.state == "ready", "should be ready, pending operator confirmation"
    assert state.is_all_checks_done is True, "should have all checks done"
    assert state.is_ready_for_flight is True, "should be ready for flight"
    assert state.current_check_feeder is None, "should not have an active check when done"

    activity.actions.confirm()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_skipped is False

    assert not activity.is_current, "should have popped itself off the stack"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


@pytest.fixture
def confirmed_feeders(job: Job, machine: IMachineService) -> Sequence[Feeder]:
    feeder_names = []
    for feeder in job.feeders.values():
        feeder.is_enabled = True
        feeder.is_confirmed = True
        feeder_names.append(feeder.name)

    pstub.method(machine.initialize_feeders).return_value = feeder_names

    return list(job.feeders.values())


def test_skip_entire_workflow(
    confirmed_feeders,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Tests the workflow where all feeders have been previously confirmed, so the whole step can be skipped. This
    # should work even if feeder presence hasn't been checked.
    service = service_factory()
    activity = scenario.launch(CheckFeedersActivity(service=service))

    state = activity.state()

    assert state.state == "ready", "should have moved straight to the ready state since all feeders are good to go"
    assert state.is_optional is True, "should be optional"
    assert all(check.is_optional for check in state.check_feeders), "all checks should be optional"
    assert state.is_all_checks_done is False, "all checks shouldn't be done"
    assert state.is_ready_for_flight is True, "...but they should all be ready for flight"
    assert state.current_check_feeder is None, "should not have an active check"
    activity.save_encoded_state(example_data_path / "already_ready.json")

    activity.actions.skip()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_skipped is True

    assert not activity.is_current, "should have popped itself off the stack"


def test_cancel_before_checking_feeders(
    confirmed_feeders,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
):
    service = service_factory()
    activity = scenario.launch(CheckFeedersActivity(service=service))

    assert activity.state().state == "ready"

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None


def test_cancel_during_checking_feeders(
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
):
    service = service_factory()
    activity = scenario.launch(CheckFeedersActivity(service=service))

    assert activity.state().state == "checking_feeders"

    feeder_activity = scenario.activity(CheckFeederActivity)

    feeder_activity.actions.cancel()

    assert feeder_activity.state().was_cancelled is True
    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
