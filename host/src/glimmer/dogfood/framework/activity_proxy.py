# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Final, Protocol, cast, override

from glimmer.common.change_notifier import IListenable
from glimmer.dogfood.framework.activity_state import ActivityMeta, ActivityState, ActivitySummary
from glimmer.dogfood.framework.lifecycle import Lifecycle

from .activity import IActivity
from .activity_context import ActivityKey, ActivityKeyOrName
from .activity_handle import ActivityHandle


@dataclass(kw_only=True, slots=True, frozen=True)
class ActivityProxy[A: IActivity](IListenable):
    """A helpful proxy for interacting with activities within an `Application`.

    This proxy allows easy access to the activity's information, metadata, and the ability to run actions through the
    application machinery as if the action were invoked by the client. This is extremely useful for testing, and this
    is used extensively by `ApplicationScenario`.

    Of special note is the `.actions` property, which returns another proxy that allows invoking actions on the
    activity, for example:

    ```python
    proxy.action.do_thing()
    ```

    Would use the full `Application` machinery via `Application.run_action` to lookup and invoke the `do_thing` method
    on the underlying activity, so things like metadata will be properly update.

    NOTE: While `.activity` allows direct access to the underlying `IActivity` instance, you should avoid accessing
          in tests and instead prefer using properties exposed by the proxy along with `.actions`.

    NOTE: While `.actions` masquerades as an instance of `T`, it only allows access to method decorated with `@action`,
          if Python let us narrow the type, we would.
    """

    handle: Final[ActivityHandle] = field(repr=False)
    run_action_: Final[RunActionFn] = field(repr=False)

    _actions_proxy: ActionsProxy = field(init=False, repr=False)

    def __post_init__(self):
        object.__setattr__(self, "_actions_proxy", ActionsProxy(host_=self))

    @property
    def activity(self) -> A:
        """Returns the underlying `IActivity` instance."""
        return cast(A, self.handle.activity)

    @property
    def actions(self) -> A:
        return cast(A, self._actions_proxy)

    @property
    def id(self) -> int:
        return self.handle.id

    @property
    def key(self) -> ActivityKey:
        return self.handle.key

    @property
    def name(self) -> str:
        return self.handle.definition.name

    @property
    def summary(self) -> ActivitySummary:
        return self.handle.summary

    @property
    def meta(self) -> ActivityMeta:
        return self.handle.meta

    # NOTE: This is a method instead of property due to how limitations with Python's type system. Without this, state
    # would be untyped, which isn't very useful for tests.
    def state[S_: ActivityState](self: ActivityProxy[_ActivityWithState[S_]]) -> S_:
        return self.activity.state

    @property
    def lifecycle(self) -> Lifecycle.State:
        return self.handle.lifecycle

    @property
    def is_current(self) -> bool:
        return self.handle.is_current

    @property
    @override
    def has_listeners(self):
        return self.handle.has_listeners

    @override
    def add_listener(self, callback):
        return self.handle.add_listener(callback)

    @override
    def remove_listener(self, callback):
        self.handle.remove_listener(callback)

    @override
    def remove_listeners(self):
        self.handle.remove_listeners()

    def action_proxy(self, name: str) -> Callable[..., Any]:
        """Returns a callable that can be used to invoke an action on the activity. Typically you should use `.actions`
        instead, which uses this to automatically wire up actions."""
        key = self.key

        if name not in self.handle.definition.actions:
            msg = f"{key} has no action named {name}"
            raise AttributeError(msg)

        def action_method(*args, **kwargs):
            return self.run_action_(key, name, *args, **kwargs)

        return action_method

    def on_before_action(self, action, *args, **kwargs):
        pass

    def on_after_action(self, action, result, *args, **kwargs):
        pass


class RunActionFn(Protocol):
    def __call__(self, activity: ActivityKeyOrName, action: str, *args, **kwargs) -> Any: ...


@dataclass(kw_only=True, slots=True, frozen=True)
class ActionsProxy:
    host_: ActivityProxy

    def __getattr__(self, name: str):
        return self.host_.action_proxy(name)


# Generic type to help type ActivityProxy.state().
class _ActivityWithState[S: ActivityState](IActivity, Protocol):
    @property
    @override
    def state(self) -> S: ...
