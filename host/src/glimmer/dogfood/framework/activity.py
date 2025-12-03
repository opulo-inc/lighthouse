# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, override

from glimmer.common.change_notifier import IListenable

from .activity_state import ActivityState

if TYPE_CHECKING:
    from .activity_context import IActivityContext


class IActivity(IListenable, Protocol):
    context: IActivityContext

    @property
    def state(self) -> ActivityState: ...

    def on_start(self) -> None: ...
    def on_resume(self) -> None: ...
    def on_pause(self) -> None: ...
    def on_stop(self) -> None: ...


class IActivityWithState[S: ActivityState](IActivity, Protocol):
    @property
    @override
    def state(self) -> S: ...
