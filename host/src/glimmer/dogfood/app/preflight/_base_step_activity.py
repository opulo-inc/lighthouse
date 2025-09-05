# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.dogfood.framework import BaseActivity, action
from glimmer.dogfood.framework.activity import IActivity
from glimmer.dogfood.framework.activity_context import current_activity_context
from glimmer.dogfood.framework.navigator import INavigator


class ActivityResult(enum.StrEnum):
    CANCELLED = enum.auto()
    SKIPPED = enum.auto()
    COMPLETED = enum.auto()


class SupportsCompleters(Protocol):
    def complete_activity(self) -> None: ...
    def cancel_activity(self) -> None: ...
    def skip_activity(self) -> None: ...


def _navigator() -> INavigator:
    return current_activity_context.get().navigator


class WithCompleters(SupportsCompleters):
    """Mixin for shortcut methods to complete an activity and return cancelled, skipped, or completed."""

    @override
    def complete_activity(self):
        _navigator().pop(value=ActivityResult.COMPLETED)

    def on_cancel(self) -> None:
        pass

    @override
    def cancel_activity(self):
        self.on_cancel()
        _navigator().pop(value=ActivityResult.CANCELLED)

    def on_skip(self) -> None:
        pass

    @override
    def skip_activity(self):
        self.on_skip()
        _navigator().pop(value=ActivityResult.SKIPPED)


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


class SupportsOnChildPopped(Protocol):
    def on_child_popped(self, activity, value): ...


@dataclass
class WithPropagateCancel(SupportsOnChildPopped):
    """Mixin to propagate cancel from child activities."""

    # TODO: The indirection here because we can't use self.navigator.pop() in the on_child_popped callback, as it would
    # cause wonky stuff to happen with the activity stack. It might be worth revisiting that in the future.

    _child_cancelled: bool = field(init=False, default=False)

    # NOTE: If on_resume is overridden, the subclass *must* call self.propagate_cancel!
    def on_resume(self):
        self.propagate_cancel()

    @property
    def cancelled(self) -> bool:
        return self._child_cancelled

    def propagate_cancel(self) -> bool:
        if self._child_cancelled:
            _navigator().pop(value=ActivityResult.CANCELLED)
            return True
        return False

    @override
    def on_child_popped(self, activity, value):
        if value == ActivityResult.CANCELLED:
            self._child_cancelled = True


class WithStartChild(SupportsOnChildPopped):
    """Mixin to add helpers for starting child activities."""

    def start_child(self, activity: IActivity):
        _navigator().push(
            lambda: activity,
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


class BaseStepActivity(WithCancel, WithCompleters, BaseActivity):
    pass
