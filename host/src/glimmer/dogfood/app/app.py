# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from glimmer.cameraio import CameraIO, ICameraIO
from glimmer.common import lifespan, logging
from glimmer.common.background import Scheduler, Schedulers
from glimmer.common.events import Emitter
from glimmer.common.statemachine import InvalidStateError
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

from . import calibration, feeders, flight, flight_machine, job, preflight, preflight_machine
from .datastore import Datastore
from .events import Events
from .model import AppState, Mode
from .settings import Settings, load_settings


@dataclass(kw_only=True, repr=False, slots=True)
class App:
    settings: Final[Settings]

    machineio: Final[IMachineIO]
    cameraio: Final[ICameraIO]
    pnp: Final[PickAndPlace]
    datastore: Final[Datastore]
    schedulers: Final[Schedulers]

    log: logging.Logger = field(init=False, default_factory=lambda: logging.named("app"))

    events: Final[Events] = field(default_factory=Events)
    calibration: calibration.Service = field(init=False)
    job: job.Service = field(init=False)
    feeders: feeders.IService = field(init=False)
    preflight: preflight.Service = field(init=False)
    flight: flight.Service = field(init=False)
    autopilot: flight.Autopilot = field(init=False)

    on_state_changed: Final[Emitter[AppState]] = field(default_factory=Emitter)

    def __post_init__(self):
        with self.datastore.rw() as ds:
            ds.app_state.save(AppState())

        self.calibration = calibration.Service(
            datastore=self.datastore,
            on_changed=self.events.calibration_changed,
        )
        self._apply_calibration()

        self.feeders = feeders.Service.create(
            drivers=(
                feeders.DogtreatDriver(),
                feeders.PhotonDriver(
                    photonio=self.machineio.photonio(),
                ),
            )
        )

        self.job = job.Service(
            datastore=self.datastore,
            on_changed=self.events.job_changed,
        )

        self.preflight = preflight.Service(
            datastore=self.datastore,
            on_changed=self.events.preflight_changed,
            on_done=self.events.preflight_done,
            machine=preflight_machine.create_machine(
                pnp=self.pnp,
                feeders=self.feeders,
            ),
            job=self.job,
            calibration=self.calibration,
            images=self.datastore.images,
        )

        self.flight = flight.Service(
            datastore=self.datastore,
            on_changed=self.events.flight_changed,
            machine=flight_machine.Machine(
                pnp=self.pnp,
                feeders=self.feeders,
            ),
        )

        self.autopilot = flight.Autopilot(
            flight=self.flight,
            on_state_changed=self.events.autopilot_state_changed,
            on_advanced=self.events.autopilot_advanced,
        )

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

        datastore = Datastore(
            config_root=settings.config_path,
            state_root=settings.state_path,
            scheduler=schedulers.get("fileio"),
        )

        return cls(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
            datastore=datastore,
            schedulers=schedulers,
        )

    def lifespan(self):
        self.log.info("starting...")

        with lifespan.Stack() as stack:
            stack.enter(self.schedulers)
            stack.enter(lifespan.StartupShutdown(self.machineio))
            stack.enter(lifespan.StartupShutdown(self.cameraio))
            stack.enter(self.datastore)
            stack.enter(self.autopilot)

            self.log.success("startup complete")

            self._apply_calibration()
            self._setup_events()

            yield

            self.log.info("shutting down...")

        self.log.success("shutdown complete")

    def _apply_calibration(self):
        if self.calibration.get_or() is None:
            self.log.warning("no calibration found, using default calibration from pnp")
            self.calibration.copy_from_pnp(self.pnp)
        else:
            self.calibration.apply_to_pnp(self.pnp)
            self.log.info("applied calibration to pnp")

    def _change_mode(self, new_mode: Mode):
        self.log.info(f"changing mode to {new_mode}...")

        with self.datastore.rw() as ds:
            appstate = ds.app_state.get()
            appstate.mode = new_mode
            ds.app_state.save(appstate)
            # TODO: notify!

    def _setup_events(self):
        ...
        # TODO: Re-wire events
        # def handle_preflight_saved(preflight_: preflight.Preflight):
        #     with self.datastore.rw() as w:
        #         appstate = w.app_state.get()
        #         mode = appstate.mode

        #         if mode != Mode.PREFLIGHT:
        #             return

        #         match preflight_.outcome:
        #             case preflight.Outcome.COMPLETED:
        #                 self.log.info("preflight completed, starting flight...")
        #                 self._start_flight()
        #             case preflight.model.Outcome.CANCELLED:
        #                 self.log.info("preflight cancelled, returning to idle...")
        #                 self._change_mode(Mode.IDLE)
        #             case preflight.model.Outcome.NOT_DONE:
        #                 return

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
        self.datastore.reload()
        self.log.success("done reloading config")

    def start_preflight(self) -> preflight.Service:
        with self.datastore.rw() as ds:
            # TODO: This is a temporary solution to ensure we don't constantly fill the disk with images from previous
            # runs, but one reporting in in place we should put together a more robust and comprehensive solution for
            # cleaning up images.
            self.datastore.images.clean_all()

            job_ = ds.job.get()
            preflight_ = preflight.Preflight(job=job_)
            ds.preflight.save(preflight_)

            self._change_mode(Mode.PREFLIGHT)

        self.preflight.start()

        return self.preflight

    def _start_flight(self) -> flight.Autopilot:
        self.datastore.finish_flight_report()

        with self.datastore.rw() as ds:
            # TODO: Move ths into the flight Service.
            ds.flight.save(flight.Flight(job=ds.job.get()))
            self._change_mode(Mode.FLIGHT)

        self.datastore.start_flight_report()

        return self.autopilot

    def restart_flight(self):
        with self.datastore.rw() as ds:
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
        with self.datastore.rw() as s:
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
        with self.datastore.rw() as w:
            appstate = w.app_state.get()

            if appstate.mode != Mode.FLIGHT:
                msg = f"cannot exit flight if not in flight mode (current mode: {appstate.mode})"
                raise InvalidStateError(msg)

            flight_ = w.flight.get()
            if flight_.outcome is None:
                msg = "cannot exit flight if flight is not done"
                raise InvalidStateError(msg)

        self.log.info("exiting flight, returning to idle...")

        self.datastore.finish_flight_report()

        self._change_mode(Mode.IDLE)
