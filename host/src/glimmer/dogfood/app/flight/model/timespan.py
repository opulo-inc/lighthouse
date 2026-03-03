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
    start_ms: int = field(default_factory=time_ms)
    end_ms: int | None = None
    duration_ms: int | None = None

    def __post_init__(self):
        if self.duration_ms is None and self.end_ms is not None:
            object.__setattr__(self, "duration_ms", self.end_ms - self.start_ms)

    def with_end(self, end_ms: int | EllipsisType = ...) -> Timespan:
        if end_ms is ...:
            end_ms = time_ms()

        return Timespan(
            start_ms=self.start_ms,
            end_ms=end_ms,
        )

    def without_end(self) -> Timespan:
        return Timespan(
            start_ms=self.start_ms,
            end_ms=None,
        )
