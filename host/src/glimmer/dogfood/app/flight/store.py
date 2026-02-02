# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.events import Emitter
from glimmer.dogfood.app import job

from . import models


class IStore(Protocol):
    on_flight_saved: Emitter[models.Flight]

    def flight(self) -> models.Flight: ...
    def job(self) -> job.Job: ...

    @contextmanager
    def session(self) -> Generator[ISession]: ...


class ISession(Protocol):
    @property
    def flight(self) -> models.Flight: ...
    @property
    def job(self) -> job.Job: ...

    def save_flight(self) -> None: ...
    def save_job(self) -> None: ...


@dataclass
class StoreStub(IStore):
    job_: job.Job
    flight_: models.Flight

    on_flight_saved: Emitter[models.Flight] = field(init=False, default_factory=Emitter)

    @override
    def job(self):
        return self.job_

    @override
    def flight(self):
        return self.flight_

    @override
    @contextmanager
    def session(self):
        yield SessionStub(store=self)


@dataclass
class SessionStub(ISession):
    store: StoreStub

    @property
    @override
    def flight(self):
        return self.store.flight()

    @property
    @override
    def job(self):
        return self.store.job()

    @override
    def save_flight(self) -> None:
        self.store.on_flight_saved.fire(self.flight)

    @override
    def save_job(self) -> None:
        pass
