# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, override

from glimmer.common.change_notifier import ChangeNotifier

from .activity import ActivityState, IActivity, activity
from .activity_context import ActivityContext, activity_context
from .navigator import INavigator


@dataclass
class BaseActivity[T: ActivityState](ChangeNotifier, IActivity[T]):
    def __init_subclass__(cls) -> None:
        # Register subclasses as activities, even if they aren't explicitly marked with @activity. If they are,
        # this mark will be replaced with the one decorating the class.
        activity(cls)
        return super().__init_subclass__()

    @property
    def context(self) -> ActivityContext:
        return activity_context()

    @property
    def navigator(self) -> INavigator:
        return self.context.navigator

    def run_action_next[**P](self, action: Callable[P, Any], *args: P.args, **kwargs: P.kwargs) -> None:
        self.context.run_action_next(action, *args, **kwargs)

    @override
    def on_start(self) -> None:
        pass

    @override
    def on_resume(self) -> None:
        pass

    @override
    def on_pause(self) -> None:
        pass

    @override
    def on_stop(self) -> None:
        pass
