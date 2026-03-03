# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from types import EllipsisType

from glimmer.common.time_ext import time_ms

# TODO: It probably makes sense to move this into `common`, either for the app or for glimmer as a whole, since it's
# pretty widely applicable.


@dataclass(slots=True, kw_only=True, frozen=True)
class Timespan:
    started_ms: int = field(default_factory=time_ms)
    finished_ms: int | None = None
    duration_ms: int | None = None

    def __post_init__(self):
        if self.duration_ms is None and self.finished_ms is not None:
            object.__setattr__(self, "duration_ms", self.finished_ms - self.started_ms)

    def as_finished(self, finished_ms: int | EllipsisType = ...) -> Timespan:
        if finished_ms is ...:
            finished_ms = time_ms()

        return Timespan(
            started_ms=self.started_ms,
            finished_ms=finished_ms,
        )

    def as_unfinished(self) -> Timespan:
        return Timespan(
            started_ms=self.started_ms,
            finished_ms=None,
        )
