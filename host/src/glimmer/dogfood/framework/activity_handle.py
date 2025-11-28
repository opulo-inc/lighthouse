# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import contextvars
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from typing import TYPE_CHECKING, Any, Final, overload, override

from loglady import Logger

from glimmer.common import logging
from glimmer.common.change_notifier import ChangeNotifier
from glimmer.common.statemachine import InvalidStateError
from glimmer.common.threading.promise import Promise

from .activity import IActivity
from .activity_context import ActivityKey, IActivityContext, OnPoppedCallback
from .activity_introspection import ActionDefinition, ActionFunctionOrKey, ActionKey, ActivityDefinition
from .activity_state import ActivityMeta, ActivitySummary, CompletedAction, FailedAction, RunningAction
from .lifecycle import Lifecycle

if TYPE_CHECKING:
    from .activities_manager import ActivitiesManager


@dataclass(kw_only=True, slots=True)
class ActivityHandle(ChangeNotifier):
    """Holds and manages an instance of `IActivity`.

    This class is constructed via `Application.launch()`, you typically will not create them directly.

    Similar to Android's `ActivityRecord`, this provides the *behavior* of an activity from the application's
    perspective, managing its lifecycle, state, metadata, and invoking actions. This allows us to keep `IActivity` and
    `BaseActivity` largely "clean" - they don't pass down behavior via subclasses since the behavior is actually
    encapsulated here. This makes life easier when writing Activity classes, since you don't have to worry about
    accidentally stomping on framework behavior, and the framework doesn't have to worry about accidentally bleeding
    implementation details into user code. `ActivityContext` is used to pass information from the framework to user
    code.

    """

    # Initvars
    manager: Final[ActivitiesManager]
    activity: Final[IActivity]
    id: Final[int]
    key: Final[ActivityKey]
    on_popped: Final[OnPoppedCallback | None] = None

    # Invariant information fields, these remain the same over the lifetime of the handle.
    activity_log: Final[Logger] = field(init=False, repr=False)
    definition: Final[ActivityDefinition] = field(init=False)
    context: Final[ActivityContext] = field(init=False)

    # Internal fields
    _is_current: bool = field(default=False, init=False)
    _running_action: RunningAction | None = field(default=None, init=False)
    _completed_action: CompletedAction | FailedAction | None = field(default=None, init=False)
    _failed_actions: dict[str, FailedAction] = field(default_factory=dict, init=False)
    _value: Any | None = field(default=None, init=False)

    _lifecycle: Lifecycle = field(init=False)
    _log: Logger = field(init=False, repr=False)
    _action_counter: int = field(default=0, init=False)

    def __post_init__(self):
        self._log = logging.bind(prefix=f"framework.handle {self.id} {self.key}")

        self._lifecycle = Lifecycle(name=f"{self.key}")

        # These are public, readonly fields that are marked as final but init=False, which pyright doesn't love. It's valid for us to assign them here.
        self.activity_log = logging.bind(prefix=f"framework.activity {self.id} {self.key}")  # pyright: ignore[reportAttributeAccessIssue]
        self.definition = ActivityDefinition.create(self.activity)  # pyright: ignore[reportAttributeAccessIssue]
        self.context = ActivityContext(handle=self)  # pyright: ignore[reportAttributeAccessIssue]

        # Wire up context and listeners on the activity instance.
        self.activity.context = self.context
        self.activity.add_listener(self.notify_listeners)

    @property
    def summary(self) -> ActivitySummary:
        return ActivitySummary(
            state=self.activity.state,
            meta=self.meta,
        )

    @property
    def meta(self) -> ActivityMeta:
        return ActivityMeta(
            id=self.id,
            key=self.key,
            name=self.name,
            is_current=self._is_current,
            running_action=self._running_action,
            completed_action=self._completed_action,
            failed_actions=self._failed_actions,
            value=self._value,
        )

    #
    # Integration-facing methods
    #

    def resolve_action(self, action: ActionKey) -> ActionDefinition:
        return self.definition.actions[action]

    def start(self):
        self._is_current = True
        self.manager.call_soon_(self._perform_start)
        self._log.info("start scheduled")

    def pause(self):
        self._is_current = False
        self.manager.call_soon_(self._perform_pause)
        self._log.info("pause scheduled")

    def stop(self, value: Any = None):
        self._is_current = False

        self.activity.remove_listeners()
        self.remove_listeners()

        self.manager.call_soon_(partial(self._perform_stop, value=value))
        self._log.info("stop scheduled")

    #
    # Developer-facing methods for ActivityContext
    #

    @property
    def name(self) -> str:
        return self.key.name

    @property
    def is_current(self) -> bool:
        return self._is_current

    @property
    def lifecycle(self) -> Lifecycle.State:
        return self._lifecycle.state

    @overload
    def run_action[**P](self, action: Callable[P, Any], *args: P.args, **kwargs: P.kwargs) -> Promise[Any]: ...

    @overload
    def run_action(self, action: str, *args, **kwargs) -> Promise[Any]: ...

    def run_action(self, action: ActionFunctionOrKey, *args, **kwargs) -> Promise[Any]:
        """Schedules the given action to be in invoked soon.

        This is used both by the integration facing API (`Application`) and the developer facing API (`ActivityContext`).

        NOTE: If `action` is specified as a string, the corresponding method on the Activity must be marked with
              `@action`.
        """
        action = self._resolve_and_check_action(action)
        self.activity_log.debug(f"scheduling {action.__name__}")
        return self.manager.call_soon_(partial(self._perform_run_action, action, args, kwargs))

    def push_activity(self, activity: IActivity, *, on_popped=None):
        if not self._check_is_current("push_activity"):
            return

        self.manager.push(activity=activity, on_popped=on_popped)

    def pop_activity(self, *, value: Any | None = None):
        if not self._check_is_current("pop_activity"):
            return

        self._value = value

        self.manager.pop(value=value)

    def replace_activity(self, activity: IActivity, *, value=None, on_popped=None):
        if not self._check_is_current("replace_activity"):
            return

        self.manager.replace(activity=activity, value=value, on_popped=on_popped)

    #
    # Internals
    #

    def _perform_start(self):
        for action in self._lifecycle.start():
            method = getattr(self.activity, action.value)
            self._perform_run_action(method)
        self._log.info("started")

    def _perform_pause(self):
        for action in self._lifecycle.pause():
            method = getattr(self.activity, action.value)
            self._perform_run_action(method)
        self._log.info("paused")

    def _perform_stop(self, value: Any = None):
        for action in self._lifecycle.stop():
            method = getattr(self.activity, action.value)
            self._perform_run_action(method)

        if self.on_popped:
            self.on_popped(activity=self.activity, value=value)

        self._completed_action = None
        self._failed_actions.clear()
        self._log.info("stopped")

    def _check_is_current(self, name) -> bool:
        if not self.is_current:
            self._log.warning(f"{name}() called while not current, doing nothing")
            return False
        return True

    def _resolve_and_check_action(self, action: ActionFunctionOrKey):
        if not isinstance(action, str):
            return action

        definition = self.resolve_action(action)
        action = definition.bind(self.activity)

        if not self._lifecycle.is_at_least_started and not definition.allow_while_inactive:
            msg = (
                f"Can not execute {self.definition.name}:{definition.name} while in state {self._lifecycle.state.value}"
            )
            raise InvalidStateError(msg)

        return action

    def _perform_run_action(
        self,
        fn: Callable,
        args: Sequence[Any] | None = None,
        kwargs: Mapping[str, Any] | None = None,
    ):
        name = fn.__name__
        args = args or ()
        kwargs = kwargs or {}
        self._action_counter += 1

        log = self._log.prefix(f"{self._log.context['prefix']} {name}() {self._action_counter}")

        log.debug("running...")

        is_lifecycle_method = name in Lifecycle.Action

        if not is_lifecycle_method and not self._lifecycle.is_at_least_started:
            self._log.warn("activity is not started or active")
        if not is_lifecycle_method and not self.is_current:
            self._log.warn("activity is not current")

        self._running_action = RunningAction(id=self._action_counter, name=fn.__name__)
        self._failed_actions.pop(self._running_action.name, None)
        self.notify_listeners()

        # NOTE: Every action invocation runs under a copied context. This makes it a little easier to support async
        # actions in the future.
        context = contextvars.copy_context()

        try:
            result = context.run(fn, *args, **kwargs)

        except Exception as err:
            log.warn("failed")
            self._completed_action = FailedAction.create(self._running_action, error=err)
            self._failed_actions[self._running_action.name] = self._completed_action
            raise

        else:
            log.info("completed")
            self._completed_action = CompletedAction.create(self._running_action)
            return result

        finally:
            self._running_action = None
            self.notify_listeners()

    @override
    def __repr__(self):
        return f"{self.__class__.__name__}({self.activity.__class__.__qualname__}, key={self.key}, id={self.id}, lifecycle={self._lifecycle.state})"


@dataclass(kw_only=True, frozen=True, slots=True)
class ActivityContext(IActivityContext):
    handle: ActivityHandle

    @property
    @override
    def id(self) -> int:
        return self.handle.id

    @property
    @override
    def key(self) -> ActivityKey:
        return self.handle.key

    @property
    @override
    def is_current(self) -> bool:
        return self.handle.is_current

    @property
    @override
    def lifecycle(self) -> Lifecycle.State:
        return self.handle.lifecycle

    @property
    @override
    def log(self) -> Logger:
        return self.handle.activity_log

    @override
    def run_action(self, action, *args, **kwargs) -> None:
        self.handle.run_action(action, *args, **kwargs)

    @override
    def call_soon(self, action, *args, **kwargs) -> None:
        self.handle.manager.call_soon_(action, *args, **kwargs)

    @override
    def push_activity(self, activity, *, on_popped=None):
        self.handle.push_activity(activity, on_popped=on_popped)

    @override
    def pop_activity(self, *, value=None):
        self.handle.pop_activity(value=value)

    @override
    def replace_activity(self, activity, *, value=None, on_popped=None):
        self.handle.replace_activity(activity, value=value, on_popped=on_popped)
