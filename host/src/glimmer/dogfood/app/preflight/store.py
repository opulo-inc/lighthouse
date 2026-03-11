# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol, override

from glimmer.common.events import Event
from glimmer.dogfood.app import job
from glimmer.dogfood.app.managed_images import SupportsSaveImage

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
    on_preflight_saved: Event[SavedEvent]

    def preflight(self) -> model.Preflight: ...
    def job(self) -> job.Job: ...

    @contextmanager
    def session(self) -> Generator[ISession]: ...


class ISession(SupportsSaveImage, Protocol):
    @property
    def preflight(self) -> model.Preflight: ...
    @property
    def job(self) -> job.Job: ...

    def save_preflight(self, event: SavedEvent) -> None: ...
    def save_job(self) -> None: ...


@dataclass(kw_only=True, slots=True, frozen=True, repr=False)
class CheckStore[C: Check](check.IStore[C]):
    parent: IStore
    type: type[C]
    getter: Callable[[model.Preflight], C]

    on_saved: Event[check.SavedEvent[C]] = field(init=False, default_factory=Event)

    def __post_init__(self):
        self.parent.on_preflight_saved.add_listener(self._handle_parent_saved)

    def _handle_parent_saved(self, event: SavedEvent) -> None:
        if not isinstance(event.check, self.type):
            return
        self.on_saved.emit(check.SavedEvent(check=event.check))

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
    @override
    def job(self) -> job.Job:
        return self.store.parent.job()

    @override
    def save_job(self) -> None:
        self.parent.save_job()

    @property
    @override
    def check(self) -> C:
        return self.store.check()

    @override
    def save_check(self):
        check = self.check
        self.parent.save_preflight(
            SavedEvent(
                preflight=self.preflight,
                check=check,
            )
        )

    @override
    def save_image(self, image):
        return self.parent.save_image(image)
