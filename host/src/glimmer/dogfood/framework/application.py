# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from glimmer.common import time_ext
from glimmer.common.change_notifier import ChangeNotifier
from glimmer.common.threading.deferred import CallQueue, QueuedCall
from glimmer.common.threading.promise import Promise
from glimmer.dogfood.framework.activities_manager import ActivitiesManager
from glimmer.dogfood.framework.activity_handle import ActivityHandle

from .activity import IActivity
from .activity_context import ActivityKey, ActivityKeyOrName
from .activity_introspection import ActionDefinition
from .activity_state import ActivitySummary


@dataclass(kw_only=True, slots=True, frozen=True)
class ApplicationState:
    start_time: int
    activities: Mapping[str, ActivitySummary]
    current_activity: ActivityKey | None = field(default=None)


@dataclass(slots=True, kw_only=True)
class Application(ChangeNotifier):
    start_time: int = field(init=False, default_factory=time_ext.time_ms)
    activities: ActivitiesManager = field(init=False)

    _call_queue: CallQueue = field(init=False, repr=False, compare=False, default_factory=CallQueue)

    def __post_init__(self):
        self.activities = ActivitiesManager(call_soon_=self.call_soon)
        self.activities.add_listener(self.notify_listeners)

    @property
    def state(self) -> ApplicationState:
        return ApplicationState(
            start_time=self.start_time,
            activities=self.activities.summaries,
            current_activity=top.key if (top := self.activities.top) else None,
        )

    def launch(self, activity: IActivity) -> ActivityHandle:
        return self.activities.push(activity)

    def shutdown(self):
        while self.activities.top:
            self.activities.pop()
        self.step_until_idle()

    def step_until_idle(self, *, block: bool = False, timeout: float | None = None):
        """Steps until the current call queue is drained"""
        for _ in self._step_stream(block=block, timeout=timeout):
            pass

    def step_once(self):
        """Steps once and returns, even if there are more pending calls"""
        for _ in self._step_stream():
            break

    def call_soon(self, callback: Callable[[], Any]) -> Promise[Any]:
        call = QueuedCall(fn=callback)
        self._call_queue.put(call)
        return call.promise

    def run_action(self, activity: ActivityKeyOrName, action: str, *args, **kwargs) -> Any:
        """Schedules a given action and steps until it is done."""
        handle = self.activities.get(activity)
        promise = handle.run_action(action, *args, **kwargs)

        for _ in self._step_stream():
            if promise.settled:
                break

        return promise.result()

    def get_action_definition(self, activity: ActivityKeyOrName, action: str) -> ActionDefinition:
        handle = self.activities.get(activity)
        return handle.definition.actions[action]

    def _step_stream(self, *, block: bool = False, timeout: float | None = None):
        for call in self._call_queue.stream(block=block, timeout=timeout):
            promise = call.run()
            promise.result()
            yield promise
