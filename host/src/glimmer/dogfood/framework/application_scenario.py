# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

from pydantic import TypeAdapter

from glimmer.common.change_notifier import IListenable
from glimmer.common.pathlib_ext import PathLikeOrStr
from glimmer.common.unstructure_converter import UnstructureConverter

from .activity import IActivity, IActivityWithState
from .activity_context import ActivityKeyOrName
from .activity_introspection import ActivityDefinition
from .activity_proxy import ActivityProxy
from .activity_state import ActivityState
from .application import Application, ApplicationState
from .state_recorder import StateRecorder

"""Helpers for testing full applications, including moving between multiple activities."""


@dataclass(slots=True, kw_only=True)
class ApplicationScenario:
    """Helper for testing applications and activities.

    Similar in concept to flask's `TestClient` and aiohttp's `TestServer`/`TestClient`, this lets tests launch and
    interact with activities as if they are talking to them via the exposed RPC interface.
    """

    auto_step: bool = field(default=True)
    """If True, scenario will call `app.step()` after running any action."""

    unstructure_converter: UnstructureConverter = field(default_factory=UnstructureConverter.create_default, repr=False)
    type_adapter: TypeAdapter = field(default_factory=lambda: TypeAdapter(Any), repr=False)
    app: Application = field(default_factory=Application, init=False, repr=False)

    @property
    def state(self) -> ApplicationState:
        return self.app.state

    def step_until_idle(self):
        self.app.step_until_idle()

    def step_once(self):
        self.app.step_once()

    def shutdown(self):
        self.app.shutdown()

    def launch[T: IActivity](
        self,
        activity: T,
        *,
        step: bool = True,
        enable_recorder: bool = False,
    ) -> ActivityScenarioProxy[T]:
        """Launches a given activity and returns a *proxy* to it.

        Pushes the given activity to the top of the navigation stack, starts it, and then creates a proxy for
        interaction. See `activity()` for proxy details.
        """
        handle = self.app.launch(activity)

        proxy = ActivityScenarioProxy[T](
            scenario=self,
            run_action_=self.run_action,
            handle=handle,
        )

        if enable_recorder:
            proxy.recorder().enable()

        if step:
            self.app.step_until_idle()

        return proxy

    def activity[T: IActivity](
        self, activity_type: type[T], key: ActivityKeyOrName | None = None, *, wait: bool = True
    ) -> ActivityScenarioProxy[T]:
        """Returns a *proxy* for interacting with a given activity.

        If `wait` is false, the the activity **must** already be in the navigation stack. If it's true, scenario will
        attempt to step() until the activity is found and will raise an exception if it fails.

        The proxy allows interacting with the activity in a
        way very similar to how the client would interact with it, for example:

        ```
        activity = app.activity(MyCoolActivity)

        # activity is ActivityProxy[MyCoolActivity]

        # Invoke actions
        activity.actions.my_cool_action()

        # Review state
        activity.state.my_cool_state
        ```

        The `key` argument can be used when there is more than one instance of an activity in the stack to select
        a specific instance. If not specified, then the topmost instance is returned.

        NOTE: While the proxy allows direct access to the underlying activity instance via `activity`, prefer
              using `proxy.actions`, `proxy.state`, etc., since those invoke behaviors and enforce constraints that
              make sure interactions are done in a similar manner to the client.
        """
        if key is None:
            key = ActivityDefinition.create(activity_type).name

        activities = self.app.activities

        if wait and not activities.has(key):
            self.app.step_until_idle()

        handle = self.app.activities.get(key)

        return ActivityScenarioProxy[T](
            scenario=self,
            run_action_=self.run_action,
            handle=handle,
        )

    def run_action(self, activity: ActivityKeyOrName, action: str, *args, **kwargs):
        result = self.app.run_action(activity, action, *args, **kwargs)

        if self.auto_step:
            self.step_until_idle()

        return result

    def encode(self, value: Any) -> bytes:
        unstructure_converter = UnstructureConverter.create_default()
        type_adapter = TypeAdapter(Any)
        return type_adapter.dump_json(unstructure_converter(value), indent=4)

    def encode_and_save(self, value: Any, dest: PathLikeOrStr) -> Path:
        dest = Path(dest)
        encoded = self.encode(value)
        dest.write_bytes(encoded)
        return dest

    def encode_state(self, activity: IActivity) -> bytes:
        return self.encode(activity.state)

    def encode_state_and_save(self, activity: IActivity, dest: PathLikeOrStr) -> Path:
        return self.encode_and_save(activity.state, dest)


@dataclass(kw_only=True)
class ActivityScenarioProxy[T: IActivity](ActivityProxy[T], IListenable):
    """Extends `ActivityProxy` with some useful bits for testing."""

    scenario: Final[ApplicationScenario] = field(repr=False)
    _recorder: StateRecorder = field(init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        self._recorder = StateRecorder(self, start_disabled=True)

    # NOTE: This is a method instead of property due to how limitations with Python's type system, without it,
    # recorder would be untyped.
    def recorder[S_: ActivityState](self: ActivityScenarioProxy[IActivityWithState[S_]]) -> StateRecorder[S_]:
        return self._recorder

    @property
    def destructured_summary(self) -> Any:
        return self.scenario.unstructure_converter(self.summary)

    @property
    def destructured_state(self) -> Any:
        return self.scenario.unstructure_converter(self.state())

    @property
    def encoded_summary(self) -> bytes:
        return self.scenario.type_adapter.dump_json(self.destructured_summary, indent=2)

    @property
    def encoded_state(self) -> bytes:
        return self.scenario.type_adapter.dump_json(self.destructured_state, indent=2)

    def save_encoded_summary(self, dest: PathLikeOrStr) -> Path:
        dest = Path(dest)
        dest.write_bytes(self.encoded_summary)
        return dest

    def save_encoded_state(self, dest: PathLikeOrStr) -> Path:
        dest = Path(dest)
        dest.write_bytes(self.encoded_state)
        return dest
