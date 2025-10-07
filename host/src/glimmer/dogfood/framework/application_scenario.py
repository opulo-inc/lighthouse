# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from pydantic import TypeAdapter

from glimmer.common.change_notifier import RemoveListener, VoidCallback
from glimmer.common.pathlib_ext import PathLikeOrStr
from glimmer.common.unstructure_converter import UnstructureConverter

from .activity import (
    ActionDefinitionMap,
    ActivityDefinition,
    ActivityKey,
    ActivityState,
    IActivity,
)
from .activity_handle import ActivityHandle
from .application import Application, ApplicationState

"""Helpers for testing full applications, including moving between multiple activities."""


@dataclass(slots=True, kw_only=True, frozen=True)
class ApplicationScenario:
    """Helper for testing applications and activities.

    Similar in concept to flask's `TestClient` and aiohttp's `TestServer`/`TestClient`, this lets tests launch and
    interact with activities as if they are talking to them via the exposed RPC interface.
    """

    auto_step: bool = field(default=True)

    app: Application = field(default_factory=Application, init=False, repr=False)

    @property
    def state(self) -> ApplicationState:
        return self.app.state

    def step(self):
        self.app.step()

    def launch[T: IActivity](self, activity: T) -> T:
        """Launches a given activity and returns a *proxy* to it.

        Pushes the given activity to the top of the navigation stack, starts it, and then creates a proxy for
        interaction. See `activity()` for proxy details.
        """
        cls = activity.__class__
        self.app.navigator.push(lambda: activity)
        self.app.step()
        return self.activity(cls)

    def activity[T: IActivity](
        self,
        activity_type: type[T],
        key: ActivityKey | str | None = None,
    ) -> T:
        """Returns a *proxy* for interacting with a given activity.

        The activity **must** already be in the navigation stack. The proxy allows interacting with the activity as
        if it were a naked instance. That is:

        ```
        activity = app.activity(MyCoolActivity)  # activity is an "instance" of MyCoolActivity
        ```

        The `key` argument can be used when there is more than one instance of an activity in the stack to select
        a specific instance. If not specified, then the topmost instance is returned.

        NOTE: The proxy only allows access to `.state` and any explicitly marked `@action` methods. Access to other
              properties or methods will cause a `TypeError`. This is done so that tests are limited to the same
              interface as the client.

        You can use `ActivityProxyHandler.unproxy()` on the proxy to get the associated `ActivityProxyHandler` instance,
        which can be used to do deeper introspection into the state of the application, activity handle, and activity
        itself.
        """
        handler = ActivityProxyHandler[T].create(
            app=self,
            activity_type=activity_type,
            key=key,
        )

        proxy = handler.proxy

        return proxy

    def activity_handle[S: ActivityState = ActivityState](
        self,
        activity_type: type[IActivity[S]],
        key: ActivityKey | str | None = None,
    ) -> ActivityHandle[S]:
        """Returns the real `ActivityHandle` for the given activity.

        This handle can be used for introspecting the meta-state of an activity, like its `running_action`.
        """
        if key is None:
            key = ActivityDefinition.create(activity_type).name

        return cast(ActivityHandle[S], self.app.activities.by_key_or_name(key))

    def _dispatch_action(self, key: ActivityKey, action: str, *args, **kwargs):
        result = self.app.dispatch_action(key, action, *args, **kwargs)

        if self.auto_step:
            self.step()

        return result

    def encoded_state(self, activity: IActivity) -> bytes:
        unstructure_converter = UnstructureConverter.create_default()
        type_adapter = TypeAdapter(Any)
        return type_adapter.dump_json(unstructure_converter(activity.state), indent=2, serialize_as_any=True)

    def save_encoded_state(self, activity: IActivity, dest: PathLikeOrStr) -> Path:
        dest = Path(dest)
        encoded = self.encoded_state(activity)
        dest.write_bytes(encoded)
        return dest


@dataclass(kw_only=True, slots=True, frozen=True)
class ActivityProxyHandler[T: IActivity]:
    @classmethod
    def create(
        cls,
        app: ApplicationScenario,
        activity_type: type[T],
        key: ActivityKey | str | None = None,
    ) -> ActivityProxyHandler[T]:
        definition = ActivityDefinition.create(activity_type)
        handle = app.activity_handle(activity_type=activity_type, key=key)

        proxy = cls(
            app_scenario=app,
            type=activity_type,
            definition=definition,
            handle=handle,
        )
        return proxy

    @classmethod
    def unproxy(cls, proxy: object) -> ActivityProxyHandler[T]:
        """Given an activity proxy, returns the associated `ActivityProxyHandler` instance."""
        if not isinstance(proxy, _ActivityProxy):
            msg = f"Expected an ActivityProxy, got {type(proxy)!r}"
            raise TypeError(msg)
        return proxy._proxy_handler  # pyright: ignore[reportPrivateUsage]

    app_scenario: ApplicationScenario
    type: type[IActivity]
    definition: ActivityDefinition
    handle: ActivityHandle

    @property
    def proxy(self) -> T:
        """Returns a proxy for interacting with the Activity."""
        return cast(T, _ActivityProxy(_proxy_handler=self))

    @property
    def name(self) -> str:
        return self.definition.name

    @property
    def key(self) -> ActivityKey:
        return self.handle.key

    @property
    def activity(self) -> IActivity:
        """Returns the real bound `Activity`."""
        return self.handle.activity

    @property
    def state(self) -> ActivityState:
        return self.activity.state

    @property
    def actions(self) -> ActionDefinitionMap:
        return self.definition.actions

    def action(self, name: str) -> Callable[..., Any]:
        """Returns a callable that can be used to invoke an action on the activity."""
        if name not in self.actions:
            msg = f"{self.type!r} has no action method named {name}"
            raise AttributeError(msg)

        def action_method(*args, **kwargs):
            return self.app_scenario._dispatch_action(self.key, name, *args, **kwargs)  # pyright: ignore[reportPrivateUsage]

        return action_method


@dataclass(kw_only=True, slots=True, frozen=True)
class _ActivityProxy:
    """The actual proxy object returned by `ApplicationScenario.activity()`, which in turn uses `ActivityProxyHandler`
    to handle the proxied methods."""

    _proxy_handler: ActivityProxyHandler

    @property
    def state(self) -> ActivityState:
        return self._proxy_handler.state

    def add_listener(self, callback: VoidCallback) -> RemoveListener:
        return self._proxy_handler.activity.add_listener(callback)

    def __getattr__(self, name: str):
        return self._proxy_handler.action(name)
