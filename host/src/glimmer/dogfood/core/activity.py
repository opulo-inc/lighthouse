# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol, override


class IActivity(Protocol):
    def enter(self) -> None: ...
    def exit(self) -> None: ...


class EmptyActivity(IActivity):
    @override
    def enter(self) -> None:
        pass

    @override
    def exit(self) -> None:
        pass


class IActivityManager[DesintationT](Protocol):
    def change_activity(self, destination: DesintationT) -> None: ...


type INamedActivityManager = IActivityManager[str]


class UnsetActivityManager[T](IActivityManager[T]):
    @override
    def change_activity(self, destination: T) -> None:
        msg = f"Cannot change activity to {destination!r} because the activity manager is not set."
        raise NotImplementedError(msg)
