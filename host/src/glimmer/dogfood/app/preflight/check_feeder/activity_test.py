# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from unittest import mock

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.common.itertools_ext import first
from glimmer.dogfood.app.job import Feeder, Job
from glimmer.dogfood.framework import ApplicationScenario

from .activity import CheckFeederActivity
from .machine_service import IMachineService, create_machine_service_stub
from .model import CheckFeeder
from .service import CheckFeederService


@pytest.fixture
def feeder(job: Job) -> Feeder:
    return first(job.feeders.values())


@pytest.fixture
def machine() -> IMachineService:
    machine = create_machine_service_stub()
    return machine


@pytest.fixture
def service_factory(machine: IMachineService, feeder: Feeder) -> ServiceFactory:
    def service_factory():
        check = CheckFeeder(feeder=feeder)
        service = CheckFeederService(check=check, machine=machine)
        return service

    return service_factory


type ServiceFactory = Callable[[], CheckFeederService]


def test_basics(
    feeder: Feeder,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
):
    service = service_factory()
    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.name == feeder.name


def test_common_workflow(
    feeder: Feeder,
    machine: IMachineService,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    # Tests the common workflow of checking presence, assigning pick location, and confirming.
    service = service_factory()
    handle_complete = mock.Mock()
    service.check.on_complete.add_listener(handle_complete)

    activity = scenario.launch(CheckFeederActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "not_present", "should have immediately tried to check presence and come back empty"
    assert feeder.is_initialized is False

    # The operator attached the feeder and clicks "check presence" again...

    pstub.method(machine.check_feeder_presence).return_value = True

    activity.actions.check_presence()

    state = activity.state()
    assert state.state == "present", "should now see the feeder as present"
    assert feeder.is_initialized is True

    # The operator is ready to check the pick location...
    activity.actions.check_pick_position()

    state = activity.state()
    assert state.state == "checking_pick_position", "should now be waiting for the operator to confirm pick xyz"

    assert pstub.method(machine.move_nozzle).last_call == pstub.call(feeder.nozzle, feeder.pick_position), (
        "should have made one move towards to the pick location"
    )

    # The operator adjusts the pick location...
    activity.actions.adjust_pick_position(position=(1, 2, 3))

    state = activity.state()
    assert state.state == "checking_pick_position", "should still be at checking pick xyz"
    assert pstub.method(machine.move_nozzle).last_call == pstub.call(feeder.nozzle, (1, 2, 3)), (
        "should have moved to the provided position"
    )

    # The operator confirms the pick location...
    activity.actions.confirm_pick_position()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert feeder.is_initialized is True
    assert feeder.is_confirmed is True
    assert feeder.is_ready_for_flight is True
    assert feeder.pick_position == (1, 2, 3)

    assert handle_complete.call_count == 1, "should have saved the feeder on done"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_already_present(
    feeder: Feeder,
    machine: IMachineService,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    feeder.is_initialized = True

    service = service_factory()

    assert service.check.state == "present"

    # NOTE: Even though it's "present" going in, it'll still recheck it just to be sure.
    pstub.method(machine.check_feeder_presence).return_value = True

    service = service_factory()

    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.state == "present", "should be present since the feeder is already initialized"

    activity.save_encoded_state(example_data_path / "already_present.json")


def test_already_ready_and_skip(
    feeder: Feeder,
    service_factory: ServiceFactory,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    feeder.is_initialized = True
    feeder.is_confirmed = True
    feeder.pick_position = Vec3(1, 2, 3)
    assert feeder.is_ready_for_flight is True

    service = service_factory()
    handle_skip = mock.Mock()
    service.check.on_skip.add_listener(handle_skip)
    handle_complete = mock.Mock()
    service.check.on_complete.add_listener(handle_complete)
    handle_done = mock.Mock()
    service.check.on_done.add_listener(handle_done)

    assert service.check.state == "ready"

    activity = scenario.launch(CheckFeederActivity(service=service))

    state = activity.state()

    assert state.state == "ready", "should be ready since the feeder is already confirmed"
    assert state.is_optional is True

    activity.save_encoded_state(example_data_path / "already_ready.json")

    activity.actions.skip()

    state = activity.state()

    assert state.state == "done"
    assert feeder.is_initialized is True
    assert feeder.is_confirmed is True
    assert feeder.is_ready_for_flight is True

    assert handle_skip.call_count == 1, "should have emitted a skipped event"
    assert handle_done.call_count == 1, "should have still emitted a done event"
    assert handle_complete.call_count == 0, "should not have fired a completed event"


def test_cancel(service_factory: ServiceFactory, scenario: ApplicationScenario):
    activity = scenario.launch(CheckFeederActivity(service=service_factory()))

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
