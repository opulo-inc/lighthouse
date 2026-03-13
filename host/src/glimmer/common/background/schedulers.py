# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.common import lifespan

from .scheduler import Scheduler


@dataclass(kw_only=True, repr=False, slots=True)
class Schedulers(lifespan.SupportsLifespan):
    """A collection of named background task schedulers, which can be used to run tasks in the background with different
    characteristics, like different levels of concurrency or different exception handling behavior."""

    _schedulers: dict[str, Scheduler] = field(repr=False, init=False, default_factory=dict)
    _started: bool = False

    def add(self, scheduler: Scheduler):
        if self._started:
            msg = "can not add scheduler after starting"
            raise RuntimeError(msg)

        self._schedulers[scheduler.name] = scheduler

    def get(self, name: str) -> Scheduler:
        return self._schedulers[name]

    @override
    def lifespan(self):
        self._started = True

        try:
            with lifespan.enter(*self._schedulers.values()):
                yield self
        finally:
            self._schedulers.clear()
