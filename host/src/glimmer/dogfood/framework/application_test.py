# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass
from typing import Any, override

import pytest

from glimmer.dogfood.framework.activity_context import ActivityKey

from .application_scenario import ApplicationScenario
from .base_activity import BaseActivity
from .lifecycle import Lifecycle
from .markers import action


@pytest.fixture
def scenario() -> Generator[ApplicationScenario]:
    scenario = ApplicationScenario()
    try:
        yield scenario
    finally:
        scenario.shutdown()


@dataclass
class LifecycleActivity(BaseActivity):
    callbacks_seen: list[tuple[int, Any]]
    chain_pop: bool = False

    @override
    def on_start(self) -> None:
        self.callbacks_seen.append((self.context.id, "on_start"))

    @override
    def on_resume(self) -> None:
        self.callbacks_seen.append((self.context.id, "on_resume"))

    @override
    def on_pause(self) -> None:
        self.callbacks_seen.append((self.context.id, "on_pause"))

    @override
    def on_stop(self) -> None:
        self.callbacks_seen.append((self.context.id, "on_stop"))

    def on_child_popped(self, activity, value):
        self.callbacks_seen.append((self.context.id, ("on_child_popped", value)))
        if self.chain_pop:
            self.context.pop_activity(value=self.context.id)

    @action
    def launch_child(self):
        callbacks_seen = self.callbacks_seen
        self.context.push_activity(
            LifecycleActivity(callbacks_seen, chain_pop=self.chain_pop),
            on_popped=self.on_child_popped,
        )

    @action
    def launch_replacement(self):
        callbacks_seen = self.callbacks_seen
        self.context.replace_activity(
            LifecycleActivity(callbacks_seen),
        )

    @action
    def pop_self(self):
        self.context.pop_activity(value=self.context.id)


def test_lifecycle_callback_order_single_activity(scenario: ApplicationScenario):
    scenario.auto_step = False
    callbacks_seen = []

    # Pushing the activity
    activity = scenario.launch(LifecycleActivity(callbacks_seen), step=False)

    assert activity.lifecycle == Lifecycle.State.CREATED, "should be created right after launch"
    assert callbacks_seen == [], "No callbacks should have been run yet"
    assert activity.is_current is True, "should be the current activity, even though callbacks have not run"

    scenario.step_until_idle()
    assert activity.lifecycle == Lifecycle.State.ACTIVE, "should be active after running pending callbacks"
    assert callbacks_seen == [
        (1, "on_start"),
        (1, "on_resume"),
    ], "should have called on_start() followed by on_resume()"
    assert activity.is_current is True, "should still be the current activity"

    # Popping the activity
    callbacks_seen.clear()
    activity.actions.pop_self()

    assert activity.lifecycle == Lifecycle.State.ACTIVE, "should still be active because callbacks have no yet run"
    assert activity.is_current is False, "should no longer be the current activity, even though callbacks have not run"
    assert callbacks_seen == [], "No callbacks should have been run yet"

    scenario.step_until_idle()
    assert activity.lifecycle == Lifecycle.State.CREATED, "should be created after running pending callbacks"
    assert callbacks_seen == [
        (1, "on_pause"),
        (1, "on_stop"),
    ], "should have called on_pause() followed by on_stop()"
    assert activity.is_current is False, "should not be the current activity"


def test_lifecycle_callback_order_stacked_activities(scenario: ApplicationScenario):
    scenario.auto_step = False
    callbacks_seen = []

    activity1 = scenario.launch(LifecycleActivity(callbacks_seen), step=False)

    scenario.step_until_idle()
    activity1.actions.launch_child()
    scenario.step_until_idle()

    activity2 = scenario.activity(LifecycleActivity, "/lifecycle/lifecycle")

    assert activity1.is_current is False, "first activity shouldn't be current"
    assert activity2.is_current is True, "second activity should be current"

    assert callbacks_seen == [
        (1, "on_start"),
        (1, "on_resume"),
        # launch_child() called
        (1, "on_pause"),
        # Framework starts second activity
        (2, "on_start"),
        (2, "on_resume"),
    ]

    assert scenario.app.activities.get("lifecycle").key == ActivityKey("/lifecycle/lifecycle"), (
        "getting the activity by name should return the most deeply nested one"
    )

    # Now pop the child activity
    callbacks_seen.clear()
    activity2.actions.pop_self()

    assert activity1.is_current is True, "first activity should now be current, even before callbacks run"
    assert activity2.is_current is False, "second activity should not be current anymore"

    scenario.step_until_idle()
    assert callbacks_seen == [
        # pop_self() called
        (2, "on_pause"),
        (2, "on_stop"),
        # framework resumes first activity
        (1, ("on_child_popped", 2)),  # on_child_popped should be called before on_resume
        (1, "on_resume"),
    ]

    assert scenario.app.activities.get("lifecycle").key == ActivityKey("/lifecycle"), (
        "getting the activity by name should now return the parent, since the child has been popped"
    )

    # And finally the parent activity
    callbacks_seen.clear()
    activity1.actions.pop_self()

    assert activity1.is_current is False, "neither activity should be current"
    assert activity2.is_current is False, "neither activity should be current"

    scenario.step_until_idle()

    assert callbacks_seen == [
        # pop_self() called
        (1, "on_pause"),
        (1, "on_stop"),
    ]

    with pytest.raises(KeyError):
        scenario.app.activities.get("lifecycle")


def test_lifecycle_callback_order_replaced_activities(scenario: ApplicationScenario):
    scenario.auto_step = False
    callbacks_seen = []

    activity1 = scenario.launch(LifecycleActivity(callbacks_seen), step=False)

    scenario.step_until_idle()
    activity1.actions.launch_replacement()
    scenario.step_until_idle()

    activity2 = scenario.activity(LifecycleActivity, "/lifecycle")

    assert activity1.is_current is False, "first activity shouldn't be current"
    assert activity2.is_current is True, "second activity should be current"

    assert callbacks_seen == [
        (1, "on_start"),
        (1, "on_resume"),
        # launch_replacement() called
        (1, "on_pause"),
        (1, "on_stop"),
        # Framework starts second activity
        (2, "on_start"),
        (2, "on_resume"),
    ]

    # Now pop the second activity
    callbacks_seen.clear()
    activity2.actions.pop_self()

    assert activity1.is_current is False, "neither activity should be current"
    assert activity2.is_current is False, "neither activity should be current"

    scenario.step_until_idle()
    assert callbacks_seen == [
        # pop_self() called
        (2, "on_pause"),
        (2, "on_stop"),
    ]


def test_lifecycle_callback_order_chain_pop(scenario: ApplicationScenario):
    scenario.auto_step = False
    callbacks_seen = []

    activity1 = scenario.launch(LifecycleActivity(callbacks_seen, chain_pop=True))

    activity1.actions.launch_child()

    activity2 = scenario.activity(LifecycleActivity, "/lifecycle/lifecycle")
    activity2.actions.launch_child()

    activity3 = scenario.activity(LifecycleActivity, "/lifecycle/lifecycle/lifecycle")
    scenario.step_until_idle()

    assert activity3.is_current

    callbacks_seen.clear()

    activity3.actions.pop_self()
    scenario.step_until_idle()

    assert callbacks_seen == [
        (3, "on_pause"),
        (3, "on_stop"),
        (2, ("on_child_popped", 3)),
        (2, "on_resume"),
        (2, "on_pause"),
        (2, "on_stop"),
        (1, ("on_child_popped", 2)),
        (1, "on_resume"),
        (1, "on_pause"),
        (1, "on_stop"),
    ]
