# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Generator

import pytest

from glimmer.common.geometry.vec2 import Vec2
from glimmer.dogfood.app.preflight.common.measurement import MeasureError, Measurement
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.dogfood.framework import schema as framework_schema
from glimmer.dogfood.framework.result import Err, Ok

from .activity import CheckVisualHomeActivity
from .machine_service import MachineServiceStub
from .service import CheckVisualHomeService


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


@pytest.fixture
def scenario() -> Generator[ApplicationScenario]:
    scenario = ApplicationScenario()

    try:
        yield scenario
    finally:
        scenario.shutdown()


def test_basic_workflow(machine: MachineServiceStub, scenario: ApplicationScenario):
    # Runs through the typical workflow where visual home is required and just requires a single, successful measurement
    # to finish
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.home.state == "prepared", "should have prepared"
    assert state.home.is_optional is False, "should be required"
    activity.save_encoded_state("prepared.json")

    machine.measure_result_ = Ok(Measurement(position=Vec2(42, 24)))

    activity.actions.measure()

    state = activity.state()
    assert state.home.state == "measured", "should have successfully measured"
    assert state.home.xy == (42, 24), "should be set to the result's xy"
    assert state.home.rough_xy == (0, 0), "should be the initial xy"
    assert isinstance(state.home.result, framework_schema.Ok), "should be ok"
    activity.save_encoded_state(dest="measured.json")

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.home.state == "done", "should be done"
    assert state.home.was_manual is False, "should not be manual"
    activity.save_encoded_state(dest="done-measured.json")

    assert activity.is_current is False, "should have popped itself off the stack"


def test_optional_skip(machine: MachineServiceStub, scenario: ApplicationScenario):
    # Setup the machine to report visual home as optional
    machine.is_visually_homed_ = True
    machine.rough_xy_ = Vec2(42, 62)

    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.home.state == "prepared", "should have prepared"
    assert state.home.is_optional is True, "should be optional"
    assert state.home.xy == (42, 62), "should be set to the rough xy"
    activity.save_encoded_state("prepared-optional.json")

    activity.actions.skip()

    state = activity.state()
    assert state.home.state == "done", "should be done"
    assert state.home.was_skipped is True, "should be marked as skipped"
    assert state.home.was_manual is False, "should not be marked as manual"
    activity.save_encoded_state("skipped.json")

    assert activity.is_current is False, "should have popped itself off the stack"


def test_optional_recheck(machine: MachineServiceStub, scenario: ApplicationScenario):
    # Setup the machine to report visual home as optional
    machine.is_visually_homed_ = True
    machine.rough_xy_ = Vec2(42, 62)

    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.home.state == "prepared", "should have prepared"
    assert state.home.is_optional is True, "should be optional"
    assert state.home.xy == (42, 62), "should be set to the rough xy"

    machine.measure_result_ = Ok(Measurement(position=Vec2(42, 24)))

    activity.actions.measure()

    state = activity.state()
    assert state.home.state == "measured", "should have successfully measured"
    assert state.home.xy == (42, 24), "should be set to the result's xy"
    assert state.home.rough_xy == (42, 62), "should be the initial xy"
    assert state.home.is_optional is False, "should no longer be optional"


def test_measure_fail_and_retry(machine: MachineServiceStub, scenario: ApplicationScenario):
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    machine.measure_result_ = Err(MeasureError(message="oh no"))

    activity.actions.measure()

    state = activity.state()
    assert state.home.state == "modified", "should be set to modified, since measure failed"
    assert isinstance(state.home.result, framework_schema.Err), "should be an error"
    assert state.home.result.message == "oh no"

    machine.measure_result_ = Ok(Measurement(position=Vec2(42, 24)))

    activity.actions.measure()

    state = activity.state()
    assert state.home.state == "measured", "should be measured now that it succeeded"
    assert state.home.xy == (42, 24), "should be the result's xy"
    assert isinstance(state.home.result, framework_schema.Ok), "should be ok"


def test_measure_fail_and_manual(machine: MachineServiceStub, scenario: ApplicationScenario):
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    machine.measure_result_ = Err(MeasureError(message="oh no"))

    activity.actions.measure()

    state = activity.state()
    assert state.home.state == "modified", "should be set to modified, since measure failed"
    assert isinstance(state.home.result, framework_schema.Err), "should be an error"

    activity.actions.adjust_xy(xy=(20, 40))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.home.state == "done", "should be done"
    assert state.home.xy == (20, 40), "should be set to the manual xy"
    assert state.home.was_manual is True, "should be marked manual"
