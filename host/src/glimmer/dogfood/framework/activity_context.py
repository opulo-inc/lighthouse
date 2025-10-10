# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Any, Protocol

from loglady import Logger

if TYPE_CHECKING:
    from .activity import IActivity
    from .lifecycle import Lifecycle


class ActivityKey(PurePosixPath):
    pass


type ActivityKeyOrName = ActivityKey | str


class OnPoppedCallback(Protocol):
    def __call__(self, activity: IActivity, value: Any) -> Any: ...


class IActivityContext(Protocol):
    @property
    def id(self) -> int: ...

    @property
    def key(self) -> ActivityKey: ...

    @property
    def is_current(self) -> bool: ...

    @property
    def lifecycle(self) -> Lifecycle.State: ...

    @property
    def log(self) -> Logger: ...

    def run_action[**P](self, action: Callable[P, Any], *args: P.args, **kwargs: P.kwargs) -> None: ...

    def call_soon[**P](self, callback: Callable[P, Any], *args: P.args, **kwargs: P.kwargs) -> None: ...

    def push_activity(self, activity: IActivity, *, on_popped: OnPoppedCallback | None = None):
        """Pushes a new activity onto the stack.

        NOTE: Does nothing if this activity is not the current activity.
        """
        ...

    def pop_activity(self, *, value=None):
        """Pops this activity off the stack.

        NOTE: Does nothing if this activity is not the current activity.
        """
        ...

    def replace_activity(self, activity: IActivity, *, value: Any = None, on_popped: OnPoppedCallback | None = None):
        """Replaces this activity with another.

        NOTE: Does nothing if this activity is not the current activity.
        """
        ...
