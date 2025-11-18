# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import itertools
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol, cast

from glimmer.common.change_notifier import IListenable


class HasState[T](IListenable, Protocol):
    @property
    def state(self) -> T: ...


@dataclass(frozen=True, slots=True)
class StateRecorder[T]:
    target: HasState[T]
    history: list[T] = field(init=False, default_factory=list)

    def __post_init__(self):
        self.target.add_listener(self.capture)
        self.capture()

    def capture(self):
        self.history.append(self.target.state)

    def reset(self):
        self.history.clear()

    @property
    def latest(self) -> T:
        if not self.history:
            return self.target.state
        return self.history[-1]

    def __len__(self) -> int:
        return len(self.history)

    def history_of[V](self, attribute: str) -> Sequence[V]:  # pyright: ignore[reportInvalidTypeVarUse]
        return tuple(cast(V, getattr(state, attribute)) for state in self.history)

    def unique_history_of[V](self, attribute: str) -> Sequence[V]:  # pyright: ignore[reportInvalidTypeVarUse]
        unfiltered = self.history_of(attribute)
        return tuple(k for k, _ in itertools.groupby(unfiltered))
