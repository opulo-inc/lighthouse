# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import contextvars
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from types import MethodType
from typing import Any, Protocol, overload, override

from loglady import Logger

from glimmer.common import logging, time_ext
from glimmer.common.change_notifier import ChangeNotifier

from .activity import ActionDefinition, ActionKey, ActivityDefinition, ActivityState, IActivity
from .activity_context import ActivityContext, ActivityKey, current_activity_context
from .lifecycle import Lifecycle
from .navigator import INavigator, OnPoppedCallback
from .statemachine import InvalidStateError


@dataclass(slots=True, frozen=True, kw_only=True)
class ActivityHandleState[T: ActivityState]:
    id: int
    key: ActivityKey
    is_active: bool
    state: T
    running_action: RunningAction | None
    completed_action: CompletedAction | FailedAction | None
    failed_actions: dict[str, FailedAction]


@dataclass(kw_only=True, slots=True, frozen=True)
class RunningAction:
    id: int
    name: str
    started: int = field(default_factory=time_ext.time_ms)


@dataclass(kw_only=True, slots=True, frozen=True)
class CompletedAction:
    id: int
    name: str
    started: int
    finished: int = field(default_factory=time_ext.time_ms)

    @property
    def duration(self) -> float:
        return self.finished - self.started

    @classmethod
    def create(cls, pending: RunningAction):
        return cls(id=pending.id, name=pending.name, started=pending.started)


@dataclass(kw_only=True, slots=True, frozen=True)
class FailedAction:
    id: int
    name: str
    started: int
    finished: int = field(default_factory=time_ext.time_ms)
    error: BaseException

    @property
    def duration(self) -> float:
        return self.finished - self.started

    @classmethod
    def create(cls, pending: RunningAction, error: BaseException):
        return cls(id=pending.id, name=pending.name, started=pending.started, error=error)


class Provider(Protocol):
    def call_soon(self, callback: Callable[[], Any]) -> None: ...
    def navigator(self) -> INavigator: ...


@dataclass(kw_only=True, slots=True)
class ActivityHandle[ActivityStateT: ActivityState = ActivityState](ChangeNotifier):
    State = ActivityHandleState
    Provider = Provider

    activity: IActivity[ActivityStateT]
    definition: ActivityDefinition

    provider: Provider
    id: int = 0
    key: ActivityKey

    on_popped: OnPoppedCallback | None = None

    lifecycle: Lifecycle = field(init=False)
    action_counter: int = field(default=0, init=False)
    running_action: RunningAction | None = field(default=None, init=False)
    completed_action: CompletedAction | FailedAction | None = field(default=None, init=False)
    failed_actions: dict[str, FailedAction] = field(default_factory=dict)
    log: Logger = field(init=False, repr=False, compare=False)
    activity_log: Logger = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        self.lifecycle = Lifecycle(name=f"{self.key}")

        self.log = logging.bind(prefix=f"framework.handle {self.key}")
        self.activity_log = logging.bind(prefix=f"framework.activity {self.key}")

        self.activity.add_listener(self.notify_listeners)

    @property
    def context(self) -> ActivityContext:
        return ActivityContext(
            id=self.id,
            key=self.key,
            navigator=self.provider.navigator(),
            definition=self.definition,
            is_active=self.lifecycle.is_active,
            lifecycle=self.lifecycle.state,
            run_action_next_=self.run_method_next,
            log=self.activity_log,
        )

    @property
    def state(self) -> ActivityHandleState[ActivityStateT]:
        return ActivityHandleState[ActivityStateT](
            id=self.id,
            key=self.key,
            state=self.activity.state,
            is_active=self.lifecycle.is_active,
            running_action=self.running_action,
            completed_action=self.completed_action,
            failed_actions=self.failed_actions,
        )

    def start(self):
        for action in self.lifecycle.start():
            self.dispatch_lifecycle_method(action)

    def pause(self):
        for action in self.lifecycle.pause():
            self.dispatch_lifecycle_method(action)

    def stop(self):
        for action in self.lifecycle.stop():
            self.dispatch_lifecycle_method(action)

        self.activity.remove_listeners()
        self.remove_listeners()
        self.completed_action = None
        self.failed_actions.clear()

    #
    # Integration-facing methods
    #

    def resolve_action(self, action: ActionKey) -> tuple[ActionDefinition, MethodType]:
        return self._resolve_action(action=action)

    def dispatch_action(self, action: ActionKey, *args, **kwargs) -> Any:
        """Finds an activity method by name, checks that it's marked as an action, and runs it within the proper context.

        NOTE: This method is *integration-facing* as it's used by the `Application` and friends to dispatch actions from
              the outside world. Actions triggered internally use `run_action()`.
        """
        _, method = self._resolve_action(action)
        return self.run_in_context(method, args, kwargs)

    def dispatch_action_next(self, action: ActionKey, *args, **kwargs) -> Any:
        """Like `dispatch_action`, but defers running the action until after the current action is done."""
        self.provider.call_soon(partial(self.dispatch_action, action, *args, **kwargs))

    def dispatch_lifecycle_method(self, action: Lifecycle.Action) -> None:
        return self.run_method(action)

    #
    # Developer-facing methods
    #

    @overload
    def run_method[**P](self, action: Callable[P, Any], *args: P.args, **kwargs: P.kwargs) -> None: ...
    @overload
    def run_method(self, action: str, *args, **kwargs) -> None: ...

    def run_method(self, action: ActionKey, *args, **kwargs) -> None:
        """Runs the given method as an action.

        NOTE: Unlike `dispatch_action()` and friends, this method explicitly allows running methods *not* marked with
              `@action`. That's because this is used by `Activity` implementations via `ActivityContext`, and the
              Activity knows best. There are valid use cases for an activity to call or schedule a non-action method as
              if it were an action, like using `run_action_next()` during `on_resume()` to schedule some longer-running
              internal method in a way that doesn't leave the client thinking that `on_resume` is taking forever.
        """
        if not isinstance(action, str):
            action = action.__name__
        method = getattr(self.activity, action)
        return self.run_in_context(method, *args, **kwargs)

    @overload
    def run_method_next[**P](self, action: Callable[P, Any], *args: P.args, **kwargs: P.kwargs) -> None: ...
    @overload
    def run_method_next(self, action: str, *args, **kwargs) -> None: ...

    def run_method_next(self, action: ActionKey, *args, **kwargs):
        self.provider.call_soon(partial(self.run_method, action, *args, **kwargs))

    #
    # Lower-level methods
    #

    def run_in_context(
        self,
        fn: Callable,
        args: Sequence[Any] | None = None,
        kwargs: Mapping[str, Any] | None = None,
    ):
        args = args or ()
        kwargs = kwargs or {}

        self.action_counter += 1

        self.running_action = RunningAction(id=self.action_counter, name=fn.__name__)
        self.failed_actions.pop(self.running_action.name, None)

        self.log.info(f"running {fn.__name__}...")
        self.notify_listeners()

        # NOTE: Every action invocation runs under a copied context. This makes it a little easier to support async
        # actions in the future.
        context = contextvars.copy_context()

        try:
            result = context.run(self._call_action, fn, args, kwargs)

        except Exception as err:
            self.completed_action = FailedAction.create(self.running_action, error=err)
            self.failed_actions[self.running_action.name] = self.completed_action
            raise

        else:
            self.completed_action = CompletedAction.create(self.running_action)
            return result

        finally:
            self.running_action = None
            self.notify_listeners()

    #
    # Internals
    #

    def _resolve_action(self, action: ActionKey) -> tuple[ActionDefinition, MethodType]:
        definition = self.definition.actions[action]

        if not self.lifecycle.is_active and not definition.allow_while_inactive:
            msg = f"Can not execute {self.definition.name}:{definition.action_name} while inactive"
            raise InvalidStateError(msg)

        method = definition.resolve(self.activity)

        return definition, method

    def _call_action(self, method: Callable, args: Sequence[Any], kwargs: Mapping[str, Any]):
        current_activity_context.set(self.context)
        return method(*args, **kwargs)

    @override
    def __repr__(self):
        return f"{self.__class__.__name__}({self.activity.__class__.__qualname__}, key={self.key}, id={self.id}, lifecycle={self.lifecycle.state})"
