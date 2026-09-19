# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol

from glimmer.cameraio import CameraIO, ICameraIO
from glimmer.common import lifespan, logging
from glimmer.common.background import Scheduler, Schedulers
from glimmer.common.events import Emitter
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import flight_report
from glimmer.dogfood.common import store as storepkg
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

from . import (
    calibration,
    feeders,
    flight,
    flight_machine,
    job,
    managed_images,
    preflight,
    preflight_machine,
    service_context,
)
from .model import AppState, Mode
from .settings import Settings, load_settings


@dataclass(kw_only=True, repr=False, slots=True, frozen=True)
class Services:
    images: Final[managed_images.Store]
    calibration: Final[calibration.Service]
    job: Final[job.Service]
    feeders: Final[feeders.IService]
    preflight: Final[preflight.Service]
    flight: Final[flight.Service]
    autopilot: Final[flight.Autopilot]
    flight_report: Final[flight_report.Service]


class ReadOnlyServices(Protocol):
    images: Final[managed_images.IReader]
    job: Final[job.IReadOnlyService]
    preflight: Final[preflight.IReadOnlyService]
    flight: Final[flight.IReadOnlyService]


@dataclass(kw_only=True, repr=False, slots=True)
class App:
    settings: Final[Settings]

    machineio: Final[IMachineIO]
    cameraio: Final[ICameraIO]
    pnp: Final[PickAndPlace]
    schedulers: Final[Schedulers]

    on_state_changed: Final[Emitter[AppState]] = field(init=False, repr=False, default_factory=Emitter)
    log: logging.Logger = field(init=False, default_factory=lambda: logging.named("app"))

    _state: AppState = field(init=False, repr=False, default_factory=AppState)
    _services: Services = field(init=False, repr=False)
    _op_lock: Final[threading.RLock] = field(init=False, default_factory=threading.RLock, repr=False)

    @contextmanager
    def context(self) -> Generator[Services]:
        with self._op_lock:
            yield self._services

    @contextmanager
    def readonly_context(self) -> Generator[ReadOnlyServices]:
        yield self._services

    def __post_init__(self):
        with self._op_lock:
            self._state = AppState()

            images = managed_images.Store(
                root_path=self.settings.state_path / "images",
            )

            cal = calibration.Service(
                # TODO: Move this into a helper.
                store=storepkg.singleton.FileStore[calibration.Calibration](
                    path=self.settings.state_path / "calibration.toml",
                    encode_to=calibration.toml.encoder.encode_to,
                    decode_from=calibration.toml.decoder.decode_from,
                ),
            )

            current_job = job.Service(
                store=storepkg.singleton.MemoryStore(job.Job()),
            )

            feeders_ = feeders.Service.create(
                drivers=(
                    feeders.DogtreatDriver(),
                    feeders.PhotonDriver(
                        photonio=self.machineio.photonio(),
                    ),
                )
            )

            preflight_ = preflight.Service(
                store=storepkg.singleton.MemoryStore(),
                machine=preflight_machine.create_machine(
                    pnp=self.pnp,
                    feeders=feeders_,
                ),
                job=current_job,
                calibration=cal,
                images=images,
            )

            flight_ = flight.Service(
                store=storepkg.singleton.MemoryStore(),
                machine=flight_machine.Machine(
                    pnp=self.pnp,
                    feeders=feeders_,
                ),
                job=current_job,
                images=images,
            )

            autopilot_ = flight.Autopilot(
                flight=service_context.create_child(self.context, lambda svcs: svcs.flight),
                flight_ro=service_context.create_child(self.readonly_context, lambda svcs: svcs.flight),
            )

            flight_report_ = flight_report.Service(
                root=self.settings.state_path / "flight_reports",
                calibration=cal,
                job=current_job,
                images=images,
                flight=flight_,
            )

            self._services = Services(
                images=images,
                calibration=cal,
                job=current_job,
                feeders=feeders_,
                preflight=preflight_,
                flight=flight_,
                autopilot=autopilot_,
                flight_report=flight_report_,
            )

            self._apply_calibration()

    @classmethod
    def create(cls):
        return cls.create_with_settings_file()

    @classmethod
    def create_with_settings_file(
        cls,
        settings_file: Path | None = None,
    ):
        settings = load_settings(settings_file)
        return cls.create_with_settings(settings=settings)

    @classmethod
    def create_with_settings(
        cls,
        settings: Settings,
    ):
        log = logging.named("app.create")
        log.info("creating services...")

        machineio = LumenMachineIO(settings=settings.machineio)
        cameraio = CameraIO(settings=settings.cameraio)
        pnp = PickAndPlace(
            motion=machineio.motion(),
            cameraio=cameraio,
            settings=settings.pnp,
        )

        return cls.create_with_services(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
        )

    @classmethod
    def create_with_services(
        cls,
        settings: Settings,
        machineio: IMachineIO,
        cameraio: ICameraIO,
        pnp: PickAndPlace,
    ):
        schedulers = Schedulers()
        schedulers.add(
            Scheduler(
                name="fileio",
                concurrency=1,
            )
        )

        return cls(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
            schedulers=schedulers,
        )

    def get_state(self) -> AppState:
        return self._state

    def _set_state(self, state: AppState):
        self._state = state
        self.on_state_changed.emit(state)

    def lifespan(self):
        self.log.info("starting...")

        with lifespan.Stack() as stack:
            stack.enter(self.schedulers)
            stack.enter(lifespan.StartupShutdown(self.machineio))
            stack.enter(lifespan.StartupShutdown(self.cameraio))
            stack.enter(self._services.images)
            stack.enter(self._services.autopilot)
            stack.enter(self._services.flight_report)

            self.log.success("startup complete")

            self._apply_calibration()
            self._setup_events()
            self._load_initial_job()

            yield

            # TODO: Ensure current_job is saved!!!

            self.log.info("shutting down...")

        self.log.success("shutdown complete")

    def _apply_calibration(self):
        if self._services.calibration.get_or() is None:
            self.log.warning("no calibration found, using default calibration from pnp")
            self._services.calibration.copy_from_pnp(self.pnp)
        else:
            self._services.calibration.apply_to_pnp(self.pnp)
            self.log.info("applied calibration to pnp")

    def _change_mode(self, new_mode: Mode):
        self.log.info(f"changing mode to {new_mode}...")

        appstate = self.get_state()
        appstate.mode = new_mode
        self._set_state(appstate)

    def _setup_events(self):
        def handle_preflight_done(preflight_: preflight.Preflight, outcome: preflight.Outcome):
            self.log.info("preflight done")

            if (mode := self.get_state().mode) != Mode.PREFLIGHT:
                self.log.warning(f"preflight done but not in preflight mode, current mode: {mode}")
                return

            match outcome:
                case preflight.Outcome.COMPLETED:
                    self.log.info("preflight completed, starting flight...")
                    self._start_flight()
                case preflight.model.Outcome.CANCELLED:
                    self.log.info("preflight cancelled, returning to idle...")
                    self._change_mode(Mode.IDLE)
                case preflight.model.Outcome.NOT_DONE:
                    self.log.warning("preflight unexpectedly wasn't done?")
                    return

        self._services.preflight.on_done(handle_preflight_done)

    def _load_initial_job(self):
        # TODO: Move this into jobs/current_job service.

        job_path = self.settings.config_path / "job.toml"
        if not job_path.exists():
            self.log.warning(f"job file '{job_path}' does not exist, using empty job")
            job_path.write_text("")

        # TODO: This should probably use a Result type.
        try:
            job_ = job.toml.decoder.decode_from(job_path)
        except Exception:
            self.log.exception(f"failed to load job from '{job_path}'")
            return

        self._services.job.save(job_)

    def reload_config(self):
        self.log.info("reloading config / calibration...")
        self._apply_calibration()
        self._load_initial_job()
        self.log.success("done reloading config")

    def start_preflight(self):
        with self.context() as svcs:
            # TODO: This is a temporary solution to ensure we don't constantly fill the disk with images from previous
            # runs, but one reporting in in place we should put together a more robust and comprehensive solution for
            # cleaning up images.
            svcs.images.clean_all()

            job_ = svcs.job.get()
            preflight_ = preflight.Preflight(job=job_)

            # TODO: Put this logic into preflight itself
            svcs.preflight.store.save(preflight_)

            self._change_mode(Mode.PREFLIGHT)

            svcs.preflight.start()

    def _start_flight(self):
        with self.context() as svcs:
            svcs.flight_report.finish()

            # TODO: Move this into the flight Service.
            svcs.flight.store.save(flight.Flight(job=self._services.job.get()))

            svcs.flight_report.start()

            self._change_mode(Mode.FLIGHT)

    def restart_flight(self):
        with self.context() as svcs:
            if (mode := self.get_state().mode) != Mode.FLIGHT:
                msg = f"cannot restart flight if not in flight (current mode: {mode})"
                raise InvalidStateError(msg)

            flight_ = svcs.flight.get()
            if not flight_.is_done:
                msg = "cannot restart flight if flight is not done"
                raise InvalidStateError(msg)

            return self._start_flight()

    def testing__configure_state_as_ready_for_flight(self):
        # NOTE: This is only for testing purposes against the simulator. This allows tests to configure the state of the
        # app as if preflight had already been run, without actually running a flight.

        # Initialize and confirm all feeders
        job_ = self._services.job.get()
        for feeder in job_.feeders.values():
            self._services.feeders.initialize(feeder)
            feeder.is_initialized = True
            feeder.is_confirmed = True

        self._services.job.save(job_)

        # Setup pnp state
        self.pnp.set_homed()
        self.pnp.set_xy_calibrated()

    def testing__directly_go_to_flight(self):
        # NOTE: This is only for testing purposes against the simulator. This allows tests to skip preflight and
        # proceed directly to flight.
        self.testing__configure_state_as_ready_for_flight()
        return self._start_flight()

    def exit_flight(self):
        with self.context() as svcs:
            appstate = self.get_state()

            if appstate.mode != Mode.FLIGHT:
                msg = f"cannot exit flight if not in flight mode (current mode: {appstate.mode})"
                raise InvalidStateError(msg)

            flight_ = svcs.flight.get()
            if flight_.outcome is None:
                msg = "cannot exit flight if flight is not done"
                raise InvalidStateError(msg)

            self.log.info("exiting flight, saving report")

            svcs.flight_report.finish()

            self.log.info("report saved, returning to idle...")

            self._change_mode(Mode.IDLE)
