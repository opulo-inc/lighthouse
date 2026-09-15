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
from glimmer.dogfood.app import model as apppkg
from glimmer.dogfood.common.store import singleton

from . import calibration, flight, flight_report, job, managed_images, preflight

_job_encoder = job.toml.create_encoder()
_job_decoder = job.toml.create_decoder()


@dataclass(repr=False, slots=True)
class Datastore(SupportsLifespan):
    @dataclass(kw_only=True, slots=True, frozen=True)
    class RO:
        app_state: Final[apppkg.IReader]
        calibration: Final[calibration.IReader]
        images: Final[managed_images.IReader]
        # TODO: Rename to current_job
        job: Final[job.models.IReader]
        preflight: Final[singleton.IReader[preflight.Preflight]]
        flight: Final[singleton.IReader[flight.Flight]]

    @dataclass(kw_only=True, slots=True, frozen=True)
    class RW:
        app_state: Final[apppkg.IWriter]
        calibration: Final[calibration.IWriter]
        images: Final[managed_images.IWriter]
        # TODO: Rename to current_job
        job: Final[job.models.IWriter]
        preflight: Final[singleton.IWriter[preflight.Preflight]]
        flight: Final[singleton.IWriter[flight.Flight]]

    config_root: Final[Path]
    state_root: Final[Path]
    scheduler: Scheduler | None

    flight_report: flight_report.Reporter | None = field(init=False, default=None)
    last_flight_report: Path | None = field(init=False, default=None)

    _images: managed_images.Store = field(init=False)

    # NOTE: Datastore currently has a single coarse lock for all mutation operations, since Glimmer more or less acts as
    # a singleton daemon. The practical effect of this is that only one Session may be open at a time across all threads
    # and clients, which simplifies concurrency significantly. There might be useful cases where finer-grained locks
    # are wanted, such as locking on specific subsets of the datastore, but it's not necessary now.
    _lock: threading.RLock = field(init=False, default_factory=threading.RLock)

    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.named("datastore"))

    _app_state: singleton.MemoryStore[apppkg.AppState] = field(init=False)
    _calibration: singleton.FileStore[calibration.Calibration] = field(init=False)
    _current_job: singleton.MemoryStore[job.Job] = field(init=False)
    _preflight: singleton.MemoryStore[preflight.Preflight] = field(init=False)
    _flight: singleton.MemoryStore[flight.Flight] = field(init=False)

    def __post_init__(self):
        self._images = managed_images.Store(
            root_path=self.state_root / "images",
        )
        self._calibration = singleton.FileStore[calibration.Calibration](
            path=self.state_root / "calibration.toml",
            encode_to=calibration.toml.encoder.encode_to,
            decode_from=calibration.toml.decoder.decode_from,
        )
        self._app_state = singleton.MemoryStore[apppkg.AppState]()
        self._current_job = singleton.MemoryStore[job.Job]()
        self._preflight = singleton.MemoryStore[preflight.Preflight]()
        self._flight = singleton.MemoryStore[flight.Flight]()

    @property
    def _job_path(self) -> Path:
        return self.config_root / "job.toml"

    @property
    def _reports_path(self) -> Path:
        return self.state_root / "reports"

    @override
    def lifespan(self):
        self._log.info("Loading persistent data...")
        self.load()

        with lifespan.enter(self._images):
            yield

        self.save_all()
        self.finish_flight_report()

    def load(self):
        if not self._job_path.exists():
            self._log.warning(f"job file '{self._job_path}' does not exist, using empty job")
            self._job_path.write_text("")

        # TODO: This should probably use a Result type.
        # TODO: Move this into jobs/current_job service.
        try:
            job = _job_decoder.decode_from(self._job_path)
        except Exception:  # noqa: BLE001
            self._log.exception(f"failed to load job from '{self._job_path}'")
            return

        with self.rw() as w:
            w.job.save(job)

    def reload(self):
        with self._lock:
            self.load()

    # TODO: Remove??
    def save_all(self):
        ...
        # TODO: This doesn't current use the scheduler as right now we're only saving on shutdown, but it might be
        # useful to periodically save the datastore while Glimmer is running, and the scheduler should be used in that
        # case.
        # TODO: Rework to use jobs.
        # with self.ro() as ds:
        #     job_ = ds.job.get()
        #     if job_ is not None:
        #         _job_encoder.encode_to(job_, self._job_path)

    @property
    def images(self) -> managed_images.Store:
        return self._images

    @contextmanager
    @override
    def ro(self) -> Generator[RO]:
        yield self.RO(
            app_state=self._app_state,
            images=self._images,
            calibration=self._calibration,
            job=self._current_job,
            preflight=self._preflight,
            flight=self._flight,
        )

    @contextmanager
    @override
    def rw(self) -> Generator[RW]:
        with self._lock:
            yield self.RW(
                app_state=self._app_state,
                calibration=self._calibration,
                job=self._current_job,
                preflight=self._preflight,
                images=self._images,
                flight=self._flight,
            )

    def start_flight_report(self):
        with self._lock:
            if self.flight_report is not None:
                self.finish_flight_report()

            dest = self._reports_path / f"{ULID()}.flight.zip"

            self.flight_report = flight_report.Reporter(
                destination=dest,
                datastore=self,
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
