# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Self

from glimmer.common.statemachine import StateEnum

from .placement import Placement, is_completed


class State(StateEnum):
    NOT_STARTED = enum.auto()
    IN_PROGRESS = enum.auto()
    COMPLETED = enum.auto()
    CANCELLED = enum.auto()


# TODO: This is currently implemented as an immutable *Value Type*. This has pros and cons, and I'm not sure how I feel
# about it yet.


@dataclass(kw_only=True, frozen=True, slots=True)
class Board:
    State = State

    name: str
    placements: Mapping[str, Placement] = field(default_factory=dict)
    state: State = State.NOT_STARTED

    @property
    def is_completed(self) -> bool:
        return self.state in (State.COMPLETED, State.CANCELLED)

    def as_in_progress(self) -> Self:
        return replace(self, state=State.IN_PROGRESS)

    def as_completed(self) -> Self:
        return replace(self, state=State.COMPLETED)

    def as_cancelled(self) -> Self:
        return replace(self, state=State.CANCELLED)

    def with_placement(self, *placements: Placement) -> Self:
        new_placements = dict(self.placements) | {placement.info.name: placement for placement in placements}

        all_completed = all(is_completed(placement) for placement in new_placements.values())

        if all_completed:
            state = State.COMPLETED
        else:
            state = self.state

        return replace(self, state=state, placements=new_placements)
