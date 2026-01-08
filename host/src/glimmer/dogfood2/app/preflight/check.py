# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.statemachine import StateEnum


class Outcome(StateEnum):
    NOT_DONE = enum.auto()
    COMPLETED = enum.auto()
    SKIPPED = enum.auto()
    CANCELLED = enum.auto()


@dataclass(kw_only=True)
class Check:
    outcome: Outcome = field(init=False, default=Outcome.NOT_DONE)

    @property
    def check_name(self) -> str:
        return self.__class__.__module__

    @property
    def is_done(self) -> bool:
        return self.outcome != Outcome.NOT_DONE

    @property
    def is_cancelled(self) -> bool:
        return self.outcome == Outcome.CANCELLED
