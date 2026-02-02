# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import ClassVar, Protocol, override

from glimmer.common.events import Emitter, Event
from glimmer.common.statemachine import StateEnum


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
    def check(self) -> C: ...

    @contextmanager
    def session(self) -> Generator[ISession[C]]: ...


class ISession[C: Check]:
    @property
    def check(self) -> C: ...
    def save_check(self): ...
    def save_job(self): ...


@dataclass(frozen=True, slots=True)
class CheckSavedEvent:
    check: Check


type CheckSavedEventSubscriber = Event[CheckSavedEvent]


@dataclass
class StoreStub[C: Check](IStore[C]):
    check_: C
    on_saved: Emitter[CheckSavedEvent] = field(init=False, default_factory=Emitter)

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

    @property
    @override
    def check(self) -> C:
        return self.store.check()

    @override
    def save_check(self) -> None:
        self.store.save_check_count += 1
        self.store.on_saved.fire(CheckSavedEvent(check=self.check))

    @override
    def save_job(self) -> None:
        self.store.save_job_count += 1
        pass
