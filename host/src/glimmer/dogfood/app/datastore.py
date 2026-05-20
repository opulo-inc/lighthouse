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

from ulid import ULID

from glimmer.common import lifespan, logging
from glimmer.common.background import Scheduler
from glimmer.common.lifespan import SupportsLifespan
from glimmer.dogfood.common import datastore as ds

from . import calibration, flight_report, job, managed_images

_calibration_encoder = calibration.toml.create_encoder()
_calibration_decoder = calibration.toml.create_decoder()
_job_encoder = job.toml.create_encoder()
_job_decoder = job.toml.create_decoder()


@dataclass(repr=False, slots=True)
class Datastore(SupportsLifespan, ds.IDatastore):
    config_root: Final[Path]
    state_root: Final[Path]
    scheduler: Scheduler | None
    default_calibration: Final[calibration.Calibration]

    flight_report: flight_report.Reporter | None = field(init=False, default=None)
    last_flight_report: Path | None = field(init=False, default=None)

    _ds: ds.Memory = field(init=False, default_factory=ds.Memory)
    _images: managed_images.Store = field(init=False)

    # NOTE: Datastore currently has a single coarse lock for all mutation operations, since Glimmer more or less acts as
    # a singleton daemon. The practical effect of this is that only one Session may be open at a time across all threads
    # and clients, which simplifies concurrency significantly. There might be useful cases where finer-grained locks
    # are wanted, such as locking on specific subsets of the datastore, but it's not necessary now.
    _lock: threading.RLock = field(init=False, default_factory=threading.RLock)

    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.named("datastore"))

    def __post_init__(self):
        self._images = managed_images.Store(
            root_path=self.state_root / "images",
        )

    @property
    def _calibration_path(self) -> Path:
        return self.config_root / "calibration.toml"

    @property
    def _job_path(self) -> Path:
        return self.config_root / "job.toml"

    @property
    def _reports_path(self) -> Path:
        return self.state_root / "reports"

    @property
    @override
    def on_saved(self):
        return self._ds.on_saved

    @override
    def lifespan(self):
        self._log.info("Loading persistent data...")
        self.load()

        with lifespan.enter(self._images):
            yield

        self.save_all()
        self.finish_flight_report()

    def load(self):
        if not self._calibration_path.exists():
            self._log.warning(f"calibration file '{self._calibration_path}' does not exist, using default calibration")
            calibration = self.default_calibration
        else:
            calibration = _calibration_decoder.decode_from(self._calibration_path)

        if not self._job_path.exists():
            self._log.warning(f"job file '{self._job_path}' does not exist, using empty job")
            self._job_path.write_text("")

        # TODO: This should probably use a Result type.
        try:
            job = _job_decoder.decode_from(self._job_path)
        except Exception:  # noqa: BLE001
            self._log.exception(f"failed to load job from '{self._job_path}'")
            return

        with self._ds.writer() as s:
            s.save(calibration)
            s.save(job)

    def reload(self):
        with self._lock:
            self.load()

    def save_all(self):
        # TODO: This doesn't current use the scheduler as right now we're only saving on shutdown, but it might be
        # useful to periodically save the datastore while Glimmer is running, and the scheduler should be used in that
        # case.
        with self._ds.reader() as s:
            job_ = s.get_or(job.Job)

            if job_ is not None:
                _job_encoder.encode_to(job_, self._job_path)

            calibration_ = s.get(calibration.Calibration)
            _calibration_encoder.encode_to(calibration_, self._calibration_path)

    @property
    def images(self) -> managed_images.Store:
        return self._images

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

    def start_flight_report(self):
        with self._lock:
            if self.flight_report is not None:
                self.finish_flight_report()

            dest = self._reports_path / f"{ULID()}.flight.zip"

            self.flight_report = flight_report.Reporter(
                destination=dest,
                store=self,
                image_reader=self._images,
            )

        self.flight_report.start()

    def finish_flight_report(self):
        with self._lock:
            if self.flight_report is None:
                return

            # TODO: run in scheduler? This may take a minute.
            self.flight_report.finish()

            if isinstance((dest := self.flight_report.destination), Path):
                self.last_flight_report = dest

            self.flight_report = None
