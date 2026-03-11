# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.events import Event
from glimmer.dogfood.app import job
from glimmer.dogfood.app.managed_images import ImageOrRef, ImageRef, SupportsSaveImageStub

from . import model


class IStore(Protocol):
    on_flight_saved: Event[model.Flight]

    def flight(self) -> model.Flight: ...
    def job(self) -> job.Job: ...

    @contextmanager
    def session(self) -> Generator[ISession]: ...


class ISession(Protocol):
    @property
    def flight(self) -> model.Flight: ...
    @property
    def job(self) -> job.Job: ...

    def save_flight(self) -> None: ...
    def save_job(self) -> None: ...
    def save_image(self, image: ImageOrRef) -> ImageRef: ...


@dataclass
class StoreStub(IStore):
    job_: job.Job
    flight_: model.Flight
    save_job_count: int = field(init=False, default=0)
    save_flight_count: int = field(init=False, default=0)

    on_flight_saved: Event[model.Flight] = field(init=False, default_factory=Event, repr=False)
    save_image_stub: SupportsSaveImageStub = field(init=False, default_factory=SupportsSaveImageStub, repr=False)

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
        self.store.save_flight_count += 1
        self.store.on_flight_saved.emit(self.flight)

    @override
    def save_job(self) -> None:
        self.store.save_job_count += 1
        pass

    @override
    def save_image(self, image) -> ImageRef:
        return self.store.save_image_stub.save_image(image)
