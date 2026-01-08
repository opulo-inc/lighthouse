# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.dogfood2.app.job import IRepository as JobRepository
from glimmer.dogfood2.app.preflight import (
    boards,
    bottom_camera,
    feeders,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood2.app.preflight.common.check_repository import ICheckRepository

from . import model


@dataclass(repr=False)
class Repository(ChangeNotifier):
    job: Final[JobRepository]
    boards: CheckRepository[boards.Check] = field(init=False)
    bottom_camera: CheckRepository[bottom_camera.Check] = field(init=False)
    feeders: CheckRepository[feeders.Check] = field(init=False)
    mechanical_home: CheckRepository[mechanical_home.Check] = field(init=False)
    primary_nozzle: CheckRepository[primary_nozzle.Check] = field(init=False)
    review: CheckRepository[review.Review] = field(init=False)
    secondary_nozzle: CheckRepository[secondary_nozzle.Check] = field(init=False)
    visual_home: CheckRepository[visual_home.Check] = field(init=False)

    _preflight: model.Preflight | None = field(init=False, default=None)

    def __post_init__(self):
        self.boards = CheckRepository(parent_=self, getter_=lambda pf: pf.boards)
        self.bottom_camera = CheckRepository(parent_=self, getter_=lambda pf: pf.bottom_camera)
        self.feeders = CheckRepository(parent_=self, getter_=lambda pf: pf.feeders)
        self.mechanical_home = CheckRepository(parent_=self, getter_=lambda pf: pf.mechanical_home)
        self.primary_nozzle = CheckRepository(parent_=self, getter_=lambda pf: pf.primary_nozzle)
        self.review = CheckRepository(parent_=self, getter_=lambda pf: pf.review)
        self.secondary_nozzle = CheckRepository(parent_=self, getter_=lambda pf: pf.secondary_nozzle)
        self.visual_home = CheckRepository(parent_=self, getter_=lambda pf: pf.visual_home)

    def new(self) -> model.Preflight:
        self._preflight = model.Preflight(job=self.job.get())
        self.save()
        return self._preflight

    def get(self) -> model.Preflight:
        if self._preflight is None:
            msg = "preflight has not been created"
            raise RepositoryError(msg)
        return self._preflight

    def save(self):
        self.notify_listeners()


class RepositoryError(RuntimeError):
    pass


@dataclass
class CheckRepository[T](ChangeNotifier, ICheckRepository):
    # TODO: It's possible that the parent repository modifies the check and subscribers to this subset are not notified,
    # not sure if that's an actual issue in practice yet, though.

    parent_: Repository
    getter_: Callable[[model.Preflight], T]

    @override
    def get(self) -> T:
        return self.getter_(self.parent_.get())

    @override
    def save(self) -> None:
        self.parent_.save()
        self.notify_listeners()
