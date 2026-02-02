# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Final, Protocol, override

from glimmer.common.events import Emitter
from glimmer.dogfood.app import job

from . import (
    boards,
    bottom_camera,
    check,
    feeders,
    mechanical_home,
    model,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)

type Check = (
    mechanical_home.Check
    | visual_home.Check
    | primary_nozzle.Check
    | bottom_camera.Check
    | secondary_nozzle.Check
    | feeders.Check
    | boards.Check
    | review.Check
)


@dataclass
class SavedEvent:
    preflight: model.Preflight
    check: check.Check | None = None


class IStore(Protocol):
    on_preflight_saved: Emitter[SavedEvent]

    def preflight(self) -> model.Preflight: ...
    def job(self) -> job.Job: ...

    @contextmanager
    def session(self) -> Generator[ISession]: ...


class ISession(Protocol):
    @property
    def preflight(self) -> model.Preflight: ...
    @property
    def job(self) -> job.Job: ...

    def save_preflight(self, event: SavedEvent) -> None: ...
    def save_job(self) -> None: ...


@dataclass
class CheckStore[C: Check](check.IStore[C]):
    parent: IStore
    getter: Callable[[model.Preflight], C]

    @override
    def check(self) -> C:
        return self.getter(self.parent.preflight())

    @contextmanager
    def session(self) -> Generator[CheckStoreSession[C]]:
        with self.parent.session() as parent_session:
            yield CheckStoreSession(parent=parent_session, store=self)


@dataclass
class CheckStoreSession[C: Check](check.ISession[C]):
    parent: Final[ISession]
    store: Final[CheckStore]

    @property
    def preflight(self) -> model.Preflight:
        return self.store.parent.preflight()

    @property
    def job(self) -> job.Job:
        return self.store.parent.job()

    @property
    @override
    def check(self) -> C:
        return self.store.check()

    @override
    def save_job(self) -> None:
        self.parent.save_job()

    @override
    def save_check(self):
        check = self.check
        self.parent.save_preflight(
            SavedEvent(
                preflight=self.preflight,
                check=check,
            )
        )
