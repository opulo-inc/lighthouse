# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.dogfood.framework.activity_context import IActivityContext

from .activity import IActivity
from .activity_introspection import ActionDefinition, ActivityDefinition, default_name
from .markers import action, activity


@dataclass
class SimpleActivity(ChangeNotifier):
    context: IActivityContext = field(init=False)

    @property
    def state(self):
        return dict(value=42)

    def on_start(self) -> None:
        pass

    def on_resume(self) -> None:
        pass

    def on_pause(self) -> None:
        pass

    def on_stop(self) -> None:
        pass

    @action
    def do_something(self) -> str:
        return "done"

    @action
    def do_something_else(self, param: int) -> int:
        return param * 2

    def not_an_action(self):
        return "uh oh"


def test_action():
    activity = SimpleActivity()

    # Test that methods are properly marked as actions
    assert ActionDefinition.create(activity.do_something).name == "do_something"
    assert ActionDefinition.create(activity.do_something_else).name == "do_something_else"

    # Test that methods can still be called
    assert activity.do_something() == "done"
    assert activity.do_something_else(5) == 10


def test_action_definitions():
    activity = SimpleActivity()

    # Getting actions from class
    assert len(ActivityDefinition.create(SimpleActivity).actions) == 2

    # Getting actions from instance
    assert len(ActivityDefinition.create(activity).actions) == 2

    # Verify action definitions
    activity_definition = ActivityDefinition.create(activity)
    action_names = set(activity_definition.actions.keys())
    assert action_names == {"do_something", "do_something_else"}

    # Verify method references
    for _, definition in activity_definition.actions.items():
        assert isinstance(definition, ActionDefinition)
        assert callable(definition.function)


def test_activity_definition():
    # Test default options
    definition = ActivityDefinition.create(SimpleActivity())
    assert definition.name == "simple"

    @activity(name="custom_name")
    class CustomNameActivity(SimpleActivity):
        pass

    definition = ActivityDefinition.create(CustomNameActivity())
    assert definition.name == "custom_name"


def test_default_name():
    # Test with "Activity" suffix
    class MeepMoopActivity:
        pass

    assert default_name(cast(type[IActivity], MeepMoopActivity)) == "meep_moop"

    # Test with instance
    instance = MeepMoopActivity()
    assert default_name(cast(IActivity, instance)) == "meep_moop"

    # Test without "Activity" in name
    class MeepMoop:
        pass

    assert default_name(cast(type[IActivity], MeepMoop)) == "meep_moop"
