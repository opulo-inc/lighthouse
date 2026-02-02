# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.events import Emitter

from .models import Job


class IStore(Protocol):
    on_job_saved: Emitter[Job]

    def job(self) -> Job: ...

    @contextmanager
    def session(self) -> Generator[ISession]: ...


class ISession(Protocol):
    @property
    def job(self) -> Job: ...
    def save_job(self) -> None: ...


@dataclass
class StoreStub(IStore):
    job_: Job
    on_job_saved: Emitter[Job] = field(default_factory=Emitter[Job])

    @override
    def job(self) -> Job:
        return self.job_

    @override
    @contextmanager
    def session(self):
        yield SessionStub(store=self)


@dataclass
class SessionStub(ISession):
    store: StoreStub

    @property
    @override
    def job(self) -> Job:
        return self.store.job()

    @override
    def save_job(self) -> None:
        self.store.on_job_saved.fire(self.store.job_)
