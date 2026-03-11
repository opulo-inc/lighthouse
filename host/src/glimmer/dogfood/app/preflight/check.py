# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import ClassVar, Final, Protocol, override

from glimmer.common.events import Event
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.job import Job
from glimmer.dogfood.app.managed_images import SupportsSaveImage, SupportsSaveImageStub


class Outcome(StateEnum):
    NOT_DONE = enum.auto()
    COMPLETED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(kw_only=True)
class Check:
    NAME: ClassVar[str] = "unset"

    outcome: Outcome = field(init=False, default=Outcome.NOT_DONE)

    @property
    def is_done(self) -> bool:
        return self.outcome != Outcome.NOT_DONE


class IStore[C: Check](Protocol):
    on_saved: Event[SavedEvent[C]]

    def check(self) -> C: ...

    @contextmanager
    def session(self) -> Generator[ISession[C]]: ...


class ISession[C: Check](SupportsSaveImage):
    @property
    def job(self) -> Job: ...
    def save_job(self): ...

    @property
    def check(self) -> C: ...
    def save_check(self): ...


@dataclass(frozen=True, slots=True)
class SavedEvent[C: Check]:
    check: Final[C]


@dataclass
class StoreStub[C: Check](IStore[C]):
    check_: C
    job_: Job | None = None
    on_saved: Event[SavedEvent[C]] = field(init=False, default_factory=Event)

    save_check_count: int = field(init=False, default=0)
    save_job_count: int = field(init=False, default=0)

    @override
    def check(self) -> C:
        return self.check_

    @override
    @contextmanager
    def session(self) -> Generator[ISession[C]]:
        session = SessionStub(store=self)
        yield session


@dataclass
class SessionStub[C: Check](ISession[C]):
    store: StoreStub[C]
    save_image_stub: SupportsSaveImageStub = field(init=False, default_factory=SupportsSaveImageStub, repr=False)

    @property
    @override
    def job(self) -> Job:
        if self.store.job_ is None:
            msg = "job is not set in StoreStub"
            raise AssertionError(msg)
        return self.store.job_

    @override
    def save_job(self) -> None:
        self.store.save_job_count += 1
        pass

    @property
    @override
    def check(self) -> C:
        return self.store.check()

    @override
    def save_check(self) -> None:
        self.store.save_check_count += 1
        self.store.on_saved.emit(SavedEvent(check=self.check))

    @override
    def save_image(self, image):
        return self.save_image_stub.save_image(image)
