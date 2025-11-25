# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app.preflight.preflight.model import StepRecord
from glimmer.dogfood.framework import ApplicationScenario

from .activity import PreflightActivity
from .model import Preflight
from .service import PreflightService
from .step_activities import StepActivityStub
from .step_services import StepServiceFactoryStub


def test_stub_basics():
    # Simple test with stubbed steps to make sure the foundational pieces work.
    preflight = Preflight(
        steps=[
            StepRecord(name="first"),
            StepRecord(name="second"),
            StepRecord(name="third"),
        ]
    )

    step_service_factory = StepServiceFactoryStub()
    service = PreflightService(
        preflight=preflight,
        step_service_factory=step_service_factory,
    )

    scenario = ApplicationScenario()
    activity = scenario.launch(
        PreflightActivity(
            service=service,
        ),
    )

    state = activity.state()
    assert state.current_step == "first"
    assert state.steps[0].name == "first"
    assert state.steps[0].state == "in_progress"
    assert state.steps[1].name == "second"
    assert state.steps[1].state == "not_started"
    assert state.steps[2].name == "third"
    assert state.steps[2].state == "not_started"

    step_activity = scenario.activity(StepActivityStub)
    assert step_activity.state() == "first"
    step_activity.actions.complete()

    state = activity.state()
    assert state.current_step == "second"
    assert state.steps[0].name == "first"
    assert state.steps[0].state == "completed"
    assert state.steps[1].name == "second"
    assert state.steps[1].state == "in_progress"
    assert state.steps[2].name == "third"
    assert state.steps[2].state == "not_started"

    step_activity = scenario.activity(StepActivityStub)
    assert step_activity.state() == "second"
    step_activity.actions.skip()

    state = activity.state()
    assert state.current_step == "third"
    assert state.steps[0].name == "first"
    assert state.steps[0].state == "completed"
    assert state.steps[1].name == "second"
    assert state.steps[1].state == "skipped"
    assert state.steps[2].name == "third"
    assert state.steps[2].state == "in_progress"

    step_activity = scenario.activity(StepActivityStub)
    assert step_activity.state() == "third"
    step_activity.actions.complete()

    state = activity.state()
    assert state.current_step is None
    assert state.steps[0].name == "first"
    assert state.steps[0].state == "completed"
    assert state.steps[1].name == "second"
    assert state.steps[1].state == "skipped"
    assert state.steps[2].name == "third"
    assert state.steps[2].state == "completed"
