# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, field
from functools import partial
from typing import Any, override

from loglady import Logger

from glimmer.common import logging, time_ext
from glimmer.common.threading.deferred import CallQueue, QueuedCall

from .activity import ActionDefinition, ActivityClassOrFactory, ActivityDefinition, ActivityKey, IActivity
from .activity_handle import ActivityHandle, ActivityHandleState
from .change_notifier import ChangeNotifier
from .navigator import INavigator, OnPoppedCallback
from .state_converter import StateConverter

# TODO: Consider an IApplication protocol that limits it to the integration-facing API.


@dataclass(slots=True, kw_only=True)
class Application(ChangeNotifier):
    start_time: int = field(init=False, default_factory=time_ext.time_ms)
    activities: _ActivityManager = field(init=False)
    navigator: _Navigator = field(init=False)
    state_converter: StateConverter = field(init=False, default_factory=StateConverter.create_default)

    _call_queue: CallQueue = field(init=False, repr=False, compare=False, default_factory=CallQueue)

    def __post_init__(self):
        self.activities = _ActivityManager(app=self)
        self.activities.add_listener(self.notify_listeners)
        self.navigator = _Navigator(app=self)

    @property
    def state(self) -> ApplicationState:
        return ApplicationState(
            start_time=self.start_time,
            activities=self.activities.states,
            current_activity=self.activities.top.key if self.activities.top else None,
        )

    @property
    def converted_state(self) -> Any:
        return self.state_converter(self.state)

    def step(self):
        for call in self._call_queue.stream(block=False):
            promise = call.run()
            promise.result()

    def call_soon(self, callback: Callable[[], Any]):
        self._call_queue.put(QueuedCall(fn=callback))

    def dispatch_action(self, activity: ActivityKeyOrName, action: str, *args, **kwargs):
        handle = self.activities.by_key_or_name(activity)
        return handle.dispatch_action(action, *args, **kwargs)

    def action_definition(self, activity: ActivityKeyOrName, action: str) -> ActionDefinition:
        handle = self.activities.by_key_or_name(activity)
        return handle.definition.actions[action]


@dataclass(kw_only=True, slots=True, frozen=True)
class ApplicationState:
    start_time: int
    activities: dict[str, ActivityHandleState]
    current_activity: ActivityKey | None = field(default=None)


type ActivityKeyOrName = ActivityKey | str


@dataclass(kw_only=True, slots=True)
class _ActivityManager(ChangeNotifier):
    app: Application
    # activities: MapStack[str, ActivityHandle] = field(default_factory=lambda: MapStack(), init=False)
    stack: list[ActivityHandle] = field(default_factory=list, init=False)
    activity_counter: int = field(default=0, init=False)

    log: Logger = field(
        init=False,
        repr=False,
        compare=False,
        default_factory=lambda: logging.bind(prefix="framework.activities"),
    )

    @property
    def states(self) -> dict[str, ActivityHandleState]:
        return {str(item.key): item.state for item in self.stack}

    @property
    def top(self) -> ActivityHandle | None:
        with suppress(IndexError):
            return self.stack[-1]
        return None

    @property
    def top_key(self) -> ActivityKey:
        top = self.top
        if top:
            return top.key
        return ActivityKey("/")

    def by_key(self, key: ActivityKey | str) -> ActivityHandle:
        key = ActivityKey(key)

        for item in self.stack:
            if item.key == key:
                return item

        msg = f"{key!r} not found in activity stack, current items: {self.top_key!r}"
        raise KeyError(msg)

    def by_name(self, name: str) -> ActivityHandle:
        for item in reversed(self.stack):
            if item.key.name == name:
                return item

        msg = f"{name!r} not found in activity stack, current items: {self.top_key!r}"
        raise KeyError(msg)

    def by_key_or_name(self, key_or_name: ActivityKeyOrName) -> ActivityHandle:
        with suppress(KeyError):
            return self.by_key(key_or_name)
        return self.by_name(str(key_or_name))

    # TODO: Revisit whether this should take a factory or an instance. The benefit of a factory is that the framework
    # can make sure the activity's constructor is called with the correct context, although we're not currently even
    # doing that.
    def create(self, factory: ActivityClassOrFactory, *, on_popped: OnPoppedCallback | None = None) -> ActivityHandle:
        self.activity_counter += 1

        activity = factory()
        definition = ActivityDefinition.create(activity)
        key = self.top_key / definition.name

        handle = ActivityHandle(
            id=self.activity_counter,
            key=key,
            provider=_ActivityHandleProvider(app=self.app),
            activity=activity,
            definition=definition,
            on_popped=on_popped,
        )

        handle.add_listener(self.notify_listeners)

        self.log.info(f"created {handle!r}")

        return handle

    def create_and_push(self, factory: ActivityClassOrFactory, on_popped: OnPoppedCallback | None = None):
        self.push(self.create(factory, on_popped=on_popped))

    def create_and_replace(self, factory: ActivityClassOrFactory, on_popped: OnPoppedCallback | None = None):
        self._pop_top(start_top=False)
        handle = self.create(factory, on_popped=on_popped)
        self._push(handle, pause_top=False)

    def push(self, handle: ActivityHandle):
        return self._push(handle, pause_top=True)

    def pop(self, *, value: Any = None):
        self._pop_top(start_top=True, value=value)

    def pop_until(self, key: ActivityKey):
        assert self.top_key.is_relative_to(key)

        self.log.info(f"popping from {self.top_key} to {key.parent}")

        while self.top_key != key:
            self._pop_top(start_top=False)

        self._pop_top(start_top=True)

    def _push(self, handle: ActivityHandle, *, pause_top: bool):
        if pause_top and (top := self.top) is not None:
            self.log.info(f"pausing {top.key}...")
            top.pause()

        self.log.info(f"pushing {handle.key} onto the stack...")

        self.stack.append(handle)

        handle.start()

        self.log.success(f"pushed {handle.key}")

    def _pop_top(self, *, value: Any = None, start_top: bool):
        if not self.stack:
            return

        popped = self.stack.pop()

        self.log.info(f"popping {popped.key} off the stack...")

        popped.stop()
        popped.remove_listener(self.notify_listeners)

        self.log.success(f"popped {popped.key}")

        if popped.on_popped:
            # TODO: This should be run in the context of whatever launched the activity. This needs to be captured
            # by navigator.push().
            popped.on_popped(activity=popped.activity, value=value)

        if start_top and (top := self.top) is not None:
            self.log.info(f"resuming {top.key}...")
            top.start()
            self.log.success(f"{top.key} is now at the top of stack")


@dataclass(kw_only=True, slots=True, frozen=True)
class _ActivityHandleProvider(ActivityHandle.Provider):
    app: Application

    @override
    def call_soon(self, callback: Callable[[], Any]) -> None:
        return self.app.call_soon(callback)

    @override
    def navigator(self) -> INavigator:
        return self.app.navigator


@dataclass(kw_only=True, slots=True)
class _Navigator(INavigator):
    app: Application

    @property
    @override
    def top(self) -> IActivity | None:
        if (top := self.app.activities.top) is not None:
            return top.activity
        return None

    @property
    @override
    def previous(self) -> IActivity | None:
        return None

    @override
    def push(self, activity, *, on_popped=None):
        self.app.call_soon(partial(self.app.activities.create_and_push, activity, on_popped=on_popped))

    @override
    def pop(self, *, value=None):
        self.app.call_soon(partial(self.app.activities.pop, value=value))

    @override
    def pop_until(self, key: ActivityKey):
        self.app.call_soon(partial(self.app.activities.pop_until, key=key))

    @override
    def replace(self, activity: ActivityClassOrFactory, *, on_popped=None):
        self.app.call_soon(partial(self.app.activities.create_and_replace, activity, on_popped=on_popped))
