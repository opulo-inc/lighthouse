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
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

from . import calibration, feeders, flight, flight_machine, job, preflight, preflight_machine
from .datastore import Datastores
from .events import Events
from .model import AppState, Mode
from .settings import Settings, load_settings


@dataclass(kw_only=True, repr=False, slots=True, frozen=True)
class Services:
    calibration: Final[calibration.Service]
    job: Final[job.Service]
    feeders: Final[feeders.IService]
    preflight: Final[preflight.Service]
    flight: Final[flight.Service]
    autopilot: Final[flight.Autopilot]


class ReadOnlyServices(Protocol):
    job: Final[job.IReadOnlyService]
    preflight: Final[preflight.IReadOnlyService]


@dataclass(kw_only=True, repr=False, slots=True)
class App:
    settings: Final[Settings]

    machineio: Final[IMachineIO]
    cameraio: Final[ICameraIO]
    pnp: Final[PickAndPlace]
    datastores: Final[Datastores]
    schedulers: Final[Schedulers]

    log: logging.Logger = field(init=False, default_factory=lambda: logging.named("app"))

    events: Final[Events] = field(default_factory=Events)

    on_state_changed: Final[Emitter[AppState]] = field(default_factory=Emitter)

    _services: Services = field(init=False, repr=False)

    _op_lock: Final[threading.RLock] = field(init=False, default_factory=threading.RLock, repr=False)

    @contextmanager
    def context(self) -> Generator[Services]:
        with self._op_lock, self.datastores.lock:
            yield self._services

    @contextmanager
    def readonly_context(self) -> Generator[ReadOnlyServices]:
        yield self._services

    def __post_init__(self):
        self.datastores.app_state.save(AppState())

        cal = calibration.Service(
            store=self.datastores.calibration,
            on_changed=self.events.calibration_changed,
        )

        current_job = job.Service(
            store=self.datastores.current_job,
            on_changed=self.events.job_changed,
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
            store=self.datastores.preflight,
            on_changed=self.events.preflight_changed,
            on_done=self.events.preflight_done,
            machine=preflight_machine.create_machine(
                pnp=self.pnp,
                feeders=feeders_,
            ),
            job=current_job,
            calibration=cal,
            images=self.datastores.images,
        )

        # flight_ = flight.Service(
        #     store=self.datastores.flight,
        #     on_changed=self.events.flight_changed,
        #     machine=flight_machine.Machine(
        #         pnp=self.pnp,
        #         feeders=self._services.feeders,
        #     ),
        # )
        flight_ = None

        autopilot_ = flight.Autopilot(
            flight=flight_,
            on_state_changed=self.events.autopilot_state_changed,
            on_advanced=self.events.autopilot_advanced,
        )

        self._services = Services(
            calibration=cal,
            job=current_job,
            feeders=feeders_,
            preflight=preflight_,
            flight=flight_,
            autopilot=autopilot_,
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

        datastores = Datastores(
            config_root=settings.config_path,
            state_root=settings.state_path,
            scheduler=schedulers.get("fileio"),
        )

        return cls(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
            datastores=datastores,
            schedulers=schedulers,
        )

    def get_state(self) -> AppState:
        return self.datastores.app_state.get()

    def lifespan(self):
        self.log.info("starting...")

        with lifespan.Stack() as stack:
            stack.enter(self.schedulers)
            stack.enter(lifespan.StartupShutdown(self.machineio))
            stack.enter(lifespan.StartupShutdown(self.cameraio))
            stack.enter(self.datastores)
            stack.enter(self._services.autopilot)

            self.log.success("startup complete")

            self._apply_calibration()
            self._setup_events()

            yield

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

        appstate = self.datastores.app_state.get()
        appstate.mode = new_mode
        self.datastores.app_state.save(appstate)
        self.on_state_changed.emit(appstate)

    def _setup_events(self):
        def handle_preflight_done(preflight_: preflight.Preflight, outcome: preflight.Outcome):
            self.log.info("preflight done")

            if self.get_state().mode != Mode.PREFLIGHT:
                self.log.warning("preflight done but not in PREFLIGHT mode")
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

        # def handle_saved(event: object):
        #     match event.value:
        #         case preflight.Preflight() as value:
        #             handle_preflight_saved(value)
        #         case calibration.Calibration() as value:
        #             self._apply_calibration()
        #         case _:
        #             pass

        # self.datastore.on_saved.add_listener(handle_saved)

    def reload_config(self):
        self.log.info("reloading config...")
        self.datastores.reload()
        self.log.success("done reloading config")

    def start_preflight(self):
        with self.context() as svcs:
            # TODO: This is a temporary solution to ensure we don't constantly fill the disk with images from previous
            # runs, but one reporting in in place we should put together a more robust and comprehensive solution for
            # cleaning up images.
            self.datastores.images.clean_all()

            job_ = svcs.job.get()
            preflight_ = preflight.Preflight(job=job_)

            # TODO: Put this logic into preflight itself
            svcs.preflight.store.save(preflight_)

            self._change_mode(Mode.PREFLIGHT)

            svcs.preflight.start()

    def _start_flight(self):
        self.datastores.finish_flight_report()

        self._change_mode(Mode.FLIGHT)

        # with self.datastores.rw() as ds:
        #     # TODO: Move ths into the flight Service.
        #     ds.flight.save(flight.Flight(job=ds.job.get()))
        #     self._change_mode(Mode.FLIGHT)

        # self.datastores.start_flight_report()

    def restart_flight(self):
        with self.datastores.rw() as ds:
            appstate = ds.app_state.get()

            if appstate.mode != Mode.FLIGHT:
                msg = f"cannot restart flight if not in flight (current mode: {appstate.mode})"
                raise InvalidStateError(msg)

            flight_ = ds.flight.get()
            if not flight_.is_done:
                msg = "cannot restart flight if flight is not done"
                raise InvalidStateError(msg)

            return self._start_flight()

    def testing__configure_state_as_ready_for_flight(self):
        # NOTE: This is only for testing purposes against the simulator. This allows tests to configure the state of the
        # app as if preflight had already been run, without actually running a flight.

        # Initialize and confirm all feeders
        with self.datastores.rw() as s:
            job_ = s.job.get()
            for feeder in job_.feeders.values():
                self.feeders.initialize(feeder)
                feeder.is_initialized = True
                feeder.is_confirmed = True

            s.job.save(job_)

        # Setup pnp state
        self.pnp.set_homed()
        self.pnp.set_xy_calibrated()

    def testing__directly_go_to_flight(self) -> flight.Autopilot:
        # NOTE: This is only for testing purposes against the simulator. This allows tests to skip preflight and
        # proceed directly to flight.
        self.testing__configure_state_as_ready_for_flight()
        return self._start_flight()

    def exit_flight(self):
        with self.datastores.rw() as w:
            appstate = w.app_state.get()

            if appstate.mode != Mode.FLIGHT:
                msg = f"cannot exit flight if not in flight mode (current mode: {appstate.mode})"
                raise InvalidStateError(msg)

            flight_ = w.flight.get()
            if flight_.outcome is None:
                msg = "cannot exit flight if flight is not done"
                raise InvalidStateError(msg)

        self.log.info("exiting flight, returning to idle...")

        self.datastores.finish_flight_report()

        self._change_mode(Mode.IDLE)
