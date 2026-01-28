# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.common.events import Emitter
from glimmer.dogfood.app import job

from . import (
    boards,
    bottom_camera,
    check,
    errors,
    feeders,
    mechanical_home,
    model,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)


@dataclass(repr=False)
class Repository(ChangeNotifier):
    job: Final[job.IRepository]
    boards: CheckRepository[boards.Check] = field(init=False)
    bottom_camera: CheckRepository[bottom_camera.Check] = field(init=False)
    feeders: CheckRepository[feeders.Check] = field(init=False)
    mechanical_home: CheckRepository[mechanical_home.Check] = field(init=False)
    primary_nozzle: CheckRepository[primary_nozzle.Check] = field(init=False)
    review: CheckRepository[review.Check] = field(init=False)
    secondary_nozzle: CheckRepository[secondary_nozzle.Check] = field(init=False)
    visual_home: CheckRepository[visual_home.Check] = field(init=False)

    on_new: Emitter = field(init=False, default_factory=Emitter)
    on_done: Emitter[model.Outcome] = field(init=False, default_factory=Emitter)

    _preflight: model.Preflight | None = field(init=False, default=None)
    _lock: threading.RLock = field(init=False, default_factory=threading.RLock)

    def __post_init__(self):
        self.boards = CheckRepository(preflight=self, getter=lambda pf: pf.boards)
        self.bottom_camera = CheckRepository(preflight=self, getter=lambda pf: pf.bottom_camera)
        self.feeders = CheckRepository(preflight=self, getter=lambda pf: pf.feeders)
        self.mechanical_home = CheckRepository(preflight=self, getter=lambda pf: pf.mechanical_home)
        self.primary_nozzle = CheckRepository(preflight=self, getter=lambda pf: pf.primary_nozzle)
        self.review = CheckRepository(preflight=self, getter=lambda pf: pf.review)
        self.secondary_nozzle = CheckRepository(preflight=self, getter=lambda pf: pf.secondary_nozzle)
        self.visual_home = CheckRepository(preflight=self, getter=lambda pf: pf.visual_home)

    def new(self) -> model.Preflight:
        with self._lock:
            self._preflight = preflight = model.Preflight(job=self.job.get())

        self.on_new.fire()

        return preflight

    def optional(self) -> model.Preflight | None:
        return self._preflight

    def get(self) -> model.Preflight:
        if self._preflight is None:
            msg = "preflight has not been created"
            raise errors.RepositoryError(msg)
        return self._preflight

    def notify_done(self, outcome: model.Outcome | None) -> None:
        if outcome is None:
            return
        self.on_done.fire(outcome)

    @contextmanager
    def exclusive(self) -> Generator[ExclusiveContext]:
        with self._lock:
            preflight = self.get()
            context = ExclusiveContext(
                preflight=preflight,
                checkpoint=self._save,
            )

            try:
                yield context
            finally:
                self._save()

                if context.notify_done is not None:
                    self.notify_done(context.notify_done)

    def _save(self) -> None:
        self.notify_listeners()


@dataclass(kw_only=True, slots=True, repr=False)
class ExclusiveContext[V]:
    preflight: model.Preflight
    checkpoint: Final[Callable[[], None]]
    notify_done: model.Outcome | None = None


@dataclass
class CheckRepository[T](ChangeNotifier, check.IRepository):
    preflight: Repository
    getter: Callable[[model.Preflight], T]

    @override
    def optional(self) -> T | None:
        if (parent := self.preflight.optional()) is None:
            return None
        return self.getter(parent)

    @override
    def get(self) -> T:
        parent = self.preflight.get()
        check = self.getter(parent)
        current = parent.current_step

        if check is not current:
            msg = "check is not the current step"
            raise errors.StepNotCurrentError(msg)

        return check

    @override
    @contextmanager
    def exclusive(self) -> Generator[check.ExclusiveContext[T]]:
        with self.preflight.exclusive() as parent_context:
            check_ = self.get()

            context = check.ExclusiveContext(
                check=check_,
                checkpoint=parent_context.checkpoint,
            )

            try:
                yield context
            finally:
                self.notify_listeners()
