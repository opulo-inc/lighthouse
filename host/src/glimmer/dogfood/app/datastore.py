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
from glimmer.common.lifespan import SupportsLifespan
from glimmer.dogfood.common import datastore as ds

from . import calibration, job, managed_images


@dataclass(repr=False, slots=True)
class Datastore(SupportsLifespan, ds.IDatastore):
    config_root: Final[Path]
    state_root: Final[Path]
    scheduler: Scheduler | None
    default_calibration: Final[calibration.Calibration]

    _ds: ds.Memory = field(init=False, default_factory=ds.Memory)

    _calibration_storage: calibration.toml.Storage = field(init=False)
    _images_storage: managed_images.FileStorage = field(init=False)
    _job_storage: job.toml.Storage = field(init=False)

    # NOTE: Datastore currently has a single coarse lock for all mutation operations, since Glimmer more or less acts as
    # a singleton daemon. The practical effect of this is that only one Session may be open at a time across all threads
    # and clients, which simplifies concurrency significantly. There might be useful cases where finer-grained locks
    # are wanted, such as locking on specific subsets of the datastore, but it's not necessary now.
    _lock: threading.RLock = field(init=False, default_factory=threading.RLock)

    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.named("datastore"))

    def __post_init__(self):
        self._calibration_storage = calibration.toml.create_storage(
            path=self.config_root / "calibration.toml",
            scheduler=self.scheduler,
        )
        self._job_storage = job.toml.create_storage(
            path=self.config_root / "job.toml",
            scheduler=self.scheduler,
        )
        self._images_storage = managed_images.FileStorage(
            root_path=self.state_root / "images",
        )

    @property
    @override
    def on_saved(self):
        return self._ds.on_saved

    @override
    def lifespan(self):
        self._log.info("Loading persistent data...")
        self.load()

        with lifespan.enter(self._images_storage):
            yield

        self.save_all()

    def load(self):
        calibration = self._calibration_storage.load(default=self.default_calibration)
        job = self._job_storage.load()

        with self._ds.writer() as s:
            s.save(calibration)
            s.save(job)

    def save_all(self):
        with self._ds.reader() as s:
            job_ = s.get_or(job.Job)

            if job_ is not None:
                self._job_storage.save(job_)

            self._calibration_storage.save(s.get(calibration.Calibration))

    @property
    def images(self) -> managed_images.IStore:
        return self._images_storage

    @contextmanager
    @override
    def reader(self) -> Generator[ds.IReader]:
        with self._ds.reader() as reader:
            yield reader

    @contextmanager
    @override
    def writer(self) -> Generator[ds.IWriter]:
        with self._lock, self._ds.writer() as writer:
            yield writer
