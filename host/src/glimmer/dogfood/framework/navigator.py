# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any, Protocol

from .activity import ActivityClassOrFactory, ActivityKey, IActivity


class OnPoppedCallback(Protocol):
    def __call__(self, activity: IActivity, value: Any) -> Any: ...


class INavigator(Protocol):
    @property
    def top(self) -> IActivity | None: ...
    @property
    def previous(self) -> IActivity | None: ...

    def push(self, activity: ActivityClassOrFactory, *, on_popped: OnPoppedCallback | None = None): ...

    def pop(self, *, value: Any | None = None): ...

    def pop_until(self, key: ActivityKey): ...

    def replace(self, activity: ActivityClassOrFactory, *, on_popped: OnPoppedCallback | None = None): ...
