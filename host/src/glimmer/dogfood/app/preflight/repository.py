# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.common.events import Emitter
from glimmer.dogfood.app import job

from . import (
    boards,
    bottom_camera,
    feeders,
    mechanical_home,
    model,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from .check_repository import ICheckRepository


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

    def __post_init__(self):
        self.boards = CheckRepository(_parent=self, _getter=lambda pf: pf.boards)
        self.bottom_camera = CheckRepository(_parent=self, _getter=lambda pf: pf.bottom_camera)
        self.feeders = CheckRepository(_parent=self, _getter=lambda pf: pf.feeders)
        self.mechanical_home = CheckRepository(_parent=self, _getter=lambda pf: pf.mechanical_home)
        self.primary_nozzle = CheckRepository(_parent=self, _getter=lambda pf: pf.primary_nozzle)
        self.review = CheckRepository(_parent=self, _getter=lambda pf: pf.review)
        self.secondary_nozzle = CheckRepository(_parent=self, _getter=lambda pf: pf.secondary_nozzle)
        self.visual_home = CheckRepository(_parent=self, _getter=lambda pf: pf.visual_home)

    def new(self) -> model.Preflight:
        self._preflight = model.Preflight(job=self.job.get())
        self.save()
        self.on_new.fire()
        return self._preflight

    def get(self) -> model.Preflight:
        if self._preflight is None:
            msg = "preflight has not been created"
            raise RepositoryError(msg)
        return self._preflight

    def save(self):
        self.notify_listeners()

    def notify_done(self, outcome: model.Outcome | None) -> None:
        if outcome is None:
            return
        self.on_done.fire(outcome)


class RepositoryError(RuntimeError):
    pass


@dataclass
class CheckRepository[T](ChangeNotifier, ICheckRepository):
    _parent: Repository
    _getter: Callable[[model.Preflight], T]

    @override
    def get(self) -> T:
        return self._getter(self._parent.get())

    @override
    def save(self) -> None:
        self._parent.save()
        self.notify_listeners()
