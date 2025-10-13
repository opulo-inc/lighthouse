# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.dogfood.framework import BaseActivity, action
from glimmer.dogfood.framework.activity import IActivity
from glimmer.dogfood.framework.activity_context import IActivityContext


class ActivityResult(enum.StrEnum):
    CANCELLED = enum.auto()
    SKIPPED = enum.auto()
    COMPLETED = enum.auto()


class SupportsCompleters(IActivity, Protocol):
    def complete_activity(self) -> None: ...
    def cancel_activity(self) -> None: ...
    def skip_activity(self) -> None: ...


class WithCompleters(SupportsCompleters):
    """Mixin for shortcut methods to complete an activity and return cancelled, skipped, or completed."""

    @override
    def complete_activity(self):
        self.context.pop_activity(value=ActivityResult.COMPLETED)

    def on_cancel(self) -> None:
        pass

    @override
    def cancel_activity(self):
        self.on_cancel()
        self.context.pop_activity(value=ActivityResult.CANCELLED)

    def on_skip(self) -> None:
        pass

    @override
    def skip_activity(self):
        self.on_skip()
        self.context.pop_activity(value=ActivityResult.SKIPPED)


class WithCancel:
    """Mixin to add a `cancel` action to an activity."""

    @action
    def cancel(self: SupportsCompleters):
        self.cancel_activity()


class WithSkip:
    """Mixin to add a `skip` action to an activity."""

    @action
    def skip(self: SupportsCompleters):
        self.skip_activity()


class SupportsOnChildPopped(IActivity, Protocol):
    def on_child_popped(self, activity, value): ...


@dataclass
class WithPropagateCancel(SupportsOnChildPopped):
    """Mixin to help propagate cancel from child activities."""

    was_child_cancelled: bool = field(init=False, default=False)

    @override
    def on_child_popped(self, activity, value):
        if value == ActivityResult.CANCELLED:
            self.was_child_cancelled = True
            self.context.pop_activity(value=ActivityResult.CANCELLED)


class WithStartChild(SupportsOnChildPopped):
    """Mixin to add helpers for starting child activities."""

    def start_child(self, activity: IActivity):
        self.context.push_activity(
            activity,
            on_popped=self.on_child_popped,
        )

    def maybe_start_child(self, activity: IActivity | None) -> bool:
        if activity is None:
            return False
        self.start_child(activity)
        return True


class WithChild(WithStartChild, WithPropagateCancel):
    """Mixin to add helpers for starting cancelable child activities."""

    pass


@dataclass
class BaseStepActivity(WithCancel, WithCompleters, BaseActivity):
    context: IActivityContext = field(init=False, repr=False, hash=False, compare=False)
    pass
