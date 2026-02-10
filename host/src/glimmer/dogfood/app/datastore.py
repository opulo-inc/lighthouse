# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, override

from glimmer.common.events import Emitter
from glimmer.dogfood.common.background import Scheduler
from glimmer.dogfood.common.store import NotFoundError

from . import flight, job, preflight
from .model import AppState


@dataclass(repr=False, slots=True)
class Datastore(job.IStore, preflight.IStore, flight.IStore):
    persistence_root: Final[Path]
    scheduler: Scheduler | None

    # NOTE: Datastore currently has a single coarse lock for all mutation operations, since Glimmer more or less acts as
    # a singleton daemon. The practical effect of this is that only one Session may be open at a time across all threads
    # and clients, which simplifies concurrency significantly. There might be useful cases where finer-grained locks
    # are wanted, such as locking on specific subsets of the datastore, but it's not necessary now.
    _lock: threading.RLock = field(init=False, default_factory=threading.RLock)

    _app: AppState = field(init=False, default_factory=AppState)
    on_app_saved: Emitter[AppState] = field(init=False, default_factory=Emitter)

    _job: job.Job | None = field(init=False, default=None)
    _job_storage: job.toml.Storage = field(init=False)
    on_job_saved: Emitter[job.Job] = field(init=False, default_factory=Emitter)

    _preflight: preflight.Preflight | None = field(init=False, default=None)
    on_preflight_saved: Emitter[preflight.SavedEvent] = field(init=False, default_factory=Emitter)

    _flight: flight.Flight | None = field(init=False, default=None)
    on_flight_saved: Emitter[flight.Flight] = field(init=False, default_factory=Emitter)

    def __post_init__(self):
        self._job_storage = job.toml.Storage(
            root_path=self.persistence_root,
            scheduler=self.scheduler,
        )

    def load(self):
        self._job = self._job_storage.load()

    def app(self) -> AppState:
        return self._app

    @override
    def job(self) -> job.Job:
        if self._job is None:
            msg = "no job loaded!"
            raise NotFoundError(msg)
        return self._job

    @override
    def preflight(self) -> preflight.Preflight:
        if self._preflight is None:
            msg = "no preflight exists!"
            raise NotFoundError(msg)
        return self._preflight

    @override
    def flight(self) -> flight.Flight:
        if self._flight is None:
            msg = "no flight exists!"
            raise NotFoundError(msg)
        return self._flight

    @override
    @contextmanager
    def session(self) -> Generator[Session]:
        with self._lock:
            yield Session(datastore=self)


@dataclass
class Session:
    datastore: Datastore

    def app(self) -> AppState:
        return self.datastore.app()

    def save_app(self):
        self.datastore.on_app_saved.fire(self.app())

    @property
    def job(self) -> job.Job:
        return self.datastore.job()

    def save_job(self) -> None:
        self.datastore.on_job_saved.fire(self.job)

    @property
    def preflight(self) -> preflight.Preflight:
        return self.datastore.preflight()

    def create_preflight(self):
        # TODO: Check if one exists already.
        preflight_ = self.datastore._preflight = preflight.Preflight(job=self.job)  # pyright: ignore[reportPrivateUsage]
        self.save_preflight(preflight.SavedEvent(preflight=preflight_))

    def save_preflight(self, event: preflight.SavedEvent) -> None:
        self.datastore.on_preflight_saved.fire(event)

    @property
    def flight(self) -> flight.Flight:
        return self.datastore.flight()

    def create_flight(self):
        # TODO: Check if one exists already.
        self.datastore._flight = flight.Flight(job=self.job)  # pyright: ignore[reportPrivateUsage]
        self.save_flight()

    def save_flight(self) -> None:
        self.datastore.on_flight_saved.fire(self.flight)
