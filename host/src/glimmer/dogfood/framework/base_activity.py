# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, override

from loglady import Logger

from glimmer.common.change_notifier import ChangeNotifier

from .activity import ActivityState, IActivity
from .activity_context import IActivityContext
from .markers import activity


@dataclass
class BaseActivity(ChangeNotifier, IActivity):
    context: IActivityContext = field(init=False, repr=False, hash=False, compare=False)

    def __init_subclass__(cls) -> None:
        # Register subclasses as activities, even if they aren't explicitly marked with @activity. If they are,
        # this mark will be replaced with the one decorating the class.
        activity(cls)
        return super().__init_subclass__()

    def run_action[**P](self, action: Callable[P, Any], *args: P.args, **kwargs: P.kwargs) -> None:
        self.context.run_action(action, *args, **kwargs)

    @property
    def log(self) -> Logger:
        return self.context.log

    @property
    @override
    def state(self) -> ActivityState:
        return None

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
