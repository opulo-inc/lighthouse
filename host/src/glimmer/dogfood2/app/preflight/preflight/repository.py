# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.change_notifier import ChangeNotifier
from glimmer.dogfood2.app.job import IRepository as JobRepository
from glimmer.dogfood2.app.preflight.common.check_repository import ICheckRepository

from . import model


@dataclass
class Repository(ChangeNotifier):
    job: Final[JobRepository]
    _preflight: model.Preflight | None = field(init=False, default=None)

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

    # def for_check_mechanical_home(self) -> ICheckRepository[Check]:
    #     return CheckRepository(parent_=self, getter_=lambda p: p.check_mechanical_home)


class RepositoryError(RuntimeError):
    pass


@dataclass
class CheckRepository[T](ChangeNotifier, ICheckRepository):
    # TODO: Every instance of this creates a new changenotifier and therefore can leak listeners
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
