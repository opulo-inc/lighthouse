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

from glimmer.common import lifespan, logging
from glimmer.common.background import Scheduler
from glimmer.common.events import Event
from glimmer.common.lifespan import SupportsLifespan
from glimmer.dogfood.common.store import NotFoundError

from . import flight, job, managed_images, preflight
from .model import AppState


@dataclass(repr=False, slots=True)
class Datastore(job.IStore, preflight.IStore, flight.IStore, SupportsLifespan):
    config_root: Final[Path]
    state_root: Final[Path]
    scheduler: Scheduler | None

    _app: AppState = field(init=False, default_factory=AppState)
    on_app_saved: Event[AppState] = field(init=False, default_factory=Event)

    _job: job.Job | None = field(init=False, default=None)
    _job_storage: job.toml.Storage = field(init=False)
    on_job_saved: Event[job.Job] = field(init=False, default_factory=Event)

    _preflight: preflight.Preflight | None = field(init=False, default=None)
    on_preflight_saved: Event[preflight.SavedEvent] = field(init=False, default_factory=Event)

    _flight: flight.Flight | None = field(init=False, default=None)
    on_flight_saved: Event[flight.Flight] = field(init=False, default_factory=Event)

    _images_storage: managed_images.FileStorage = field(init=False)

    # NOTE: Datastore currently has a single coarse lock for all mutation operations, since Glimmer more or less acts as
    # a singleton daemon. The practical effect of this is that only one Session may be open at a time across all threads
    # and clients, which simplifies concurrency significantly. There might be useful cases where finer-grained locks
    # are wanted, such as locking on specific subsets of the datastore, but it's not necessary now.
    _lock: threading.RLock = field(init=False, default_factory=threading.RLock)

    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.named("datastore"))

    def __post_init__(self):
        self._job_storage = job.toml.create_storage(
            path=self.config_root / "job.toml",
            scheduler=self.scheduler,
        )
        self._images_storage = managed_images.FileStorage(
            root_path=self.state_root / "images",
        )

    @override
    def lifespan(self):
        self._log.info("Loading persistent data...")
        self.load()

        with lifespan.enter(self._images_storage):
            yield

        if self._job is not None:
            self._job_storage.save(self._job)

        # TODO: Ensure that all pending writes are flushed.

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

    @property
    def images(self) -> managed_images.SupportsReadImage:
        return self._images_storage

    def clean_all_images(self):
        self._images_storage.clean_all()

    @override
    @contextmanager
    def session(self) -> Generator[Session]:
        with self._lock:
            yield Session(datastore=self)


@dataclass
class Session:
    datastore: Datastore

    @property
    def app(self) -> AppState:
        return self.datastore.app()

    def save_app(self):
        self.datastore.on_app_saved.emit(self.app)

    @property
    def job(self) -> job.Job:
        return self.datastore.job()

    def save_job(self) -> None:
        self.datastore.on_job_saved.emit(self.job)

    @property
    def preflight(self) -> preflight.Preflight:
        return self.datastore.preflight()

    def create_preflight(self):
        # NOTE: If one is already in progress, it'll be overwritten. Typically not an issue, though.
        preflight_ = self.datastore._preflight = preflight.Preflight(job=self.job)  # pyright: ignore[reportPrivateUsage]
        self.save_preflight(preflight.SavedEvent(preflight=preflight_))

    def save_preflight(self, event: preflight.SavedEvent) -> None:
        self.datastore.on_preflight_saved.emit(event)

    @property
    def flight(self) -> flight.Flight:
        return self.datastore.flight()

    def create_flight(self):
        self.datastore._flight = flight.Flight(job=self.job)  # pyright: ignore[reportPrivateUsage]
        self.save_flight()

    def save_flight(self) -> None:
        self.datastore.on_flight_saved.emit(self.flight)

    def save_image(self, image: managed_images.ImageOrRef) -> managed_images.ImageRef:
        return self.datastore._images_storage.save_image(image)  # pyright: ignore[reportPrivateUsage]
