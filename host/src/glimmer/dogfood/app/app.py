# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from glimmer.cameraio import ICameraIO
from glimmer.cameraio.cameraio import CameraIO
from glimmer.common import logging
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app.model import Mode
from glimmer.dogfood.common import lifespan
from glimmer.dogfood.common.background import Scheduler, Schedulers
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

from . import feeders, flight, flight_machine, job, managed_images, preflight, preflight_machine
from .datastore import Datastore
from .settings import Settings, load_settings


@dataclass(kw_only=True, repr=False, slots=True)
class App:
    settings: Final[Settings]

    machineio: Final[IMachineIO]
    cameraio: Final[ICameraIO]
    pnp: Final[PickAndPlace]
    datastore: Final[Datastore]
    feeders: Final[feeders.FeederServices]
    schedulers: Final[Schedulers]
    images: Final[managed_images.Manager]

    log: logging.Logger = field(init=False, default_factory=lambda: logging.named("app"))

    job: job.Service = field(init=False)
    preflight: preflight.Service = field(init=False)
    flight: flight.Service = field(init=False)
    flight_runner: flight.Runner = field(init=False)

    def __post_init__(self):
        self.job = job.Service(store=self.datastore)

        self.preflight = preflight.Service(
            store=self.datastore,
            machine=preflight_machine.create_machine(
                pnp=self.pnp,
                feeders=self.feeders,
            ),
            image_saver=self.images,
        )

        self.flight = flight.Service(
            store=self.datastore,
            machine=flight_machine.Machine(
                pnp=self.pnp,
                feeders=self.feeders,
            ),
            image_saver=self.images,
        )

        self.flight_runner = flight.Runner(
            create_flight=lambda: self.flight,
        )

    @classmethod
    def create_with_config_path(
        cls,
        config_path: Path | None = None,
    ):
        log = logging.named("app.create")

        log.info("loading settings...")
        settings = load_settings(config_path)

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
        images: managed_images.Manager | None = None,
    ):
        schedulers = Schedulers()
        schedulers.add(
            Scheduler(
                name="fileio",
                concurrency=1,
            )
        )

        datastore = Datastore(
            settings.config_path,
            scheduler=schedulers.get("fileio"),
        )

        feeders_ = feeders.FeederServices(
            services=[
                feeders.DogtreatFeeders(),
                feeders.PhotonFeeders(photonio=machineio.photonio()),
            ],
        )

        if images is None:
            images = managed_images.Manager(root=settings.state_path / "images")

        return cls(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
            datastore=datastore,
            feeders=feeders_,
            schedulers=schedulers,
            images=images,
        )

    def lifespan(self):
        self.log.info("starting...")

        with lifespan.Stack() as stack:
            stack.enter(self.schedulers)
            stack.enter(lifespan.StartupShutdown(self.machineio))
            stack.enter(lifespan.StartupShutdown(self.cameraio))
            stack.enter(self._persistence_lifespan)
            stack.enter(self.images)
            stack.enter(self._feeders_lifespan)
            stack.enter(self.flight_runner)

            self.log.success("startup complete")

            self._setup_events()

            yield

            self.log.info("shutting down...")

        self.log.success("shutdown complete")

    def _persistence_lifespan(self):
        self.log.info("loading persistent data...")
        self.datastore.load()

        yield

        # TODO: Ensure data is saved on exit?

    def _feeders_lifespan(self):
        self.log.info("configuring feeder services...")
        self.feeders.reconfigure(list(self.datastore.job().feeders.values()))

        self.log.info("initializing feeder services...")
        self.feeders.initialize()

        yield

    def _change_mode(self, new_mode: Mode):
        self.log.info(f"changing mode to {new_mode}...")

        with self.datastore.session() as s:
            s.app.mode = new_mode
            s.save_app()

    def _setup_events(self):
        ds = self.datastore

        def handle_job_saved(job: job.Job):
            self.log.info("job saved, updating feeder services...")
            self.feeders.reconfigure(list(job.feeders.values()))

        ds.on_job_saved.add_listener(handle_job_saved)

        def handle_preflight_saved(event: preflight.SavedEvent):
            mode = self.datastore.app().mode
            if mode != Mode.PREFLIGHT:
                return

            match event.preflight.outcome:
                case preflight.Outcome.COMPLETED:
                    self.log.info("preflight completed, starting flight...")
                    self._start_flight()
                case preflight.model.Outcome.CANCELLED:
                    self.log.info("preflight cancelled, returning to idle...")
                    self._change_mode(Mode.IDLE)
                case preflight.model.Outcome.NOT_DONE:
                    return

        ds.on_preflight_saved.add_listener(handle_preflight_saved)

    def start_preflight(self) -> preflight.Service:
        with self.datastore.session() as s:
            # TODO: This is a temporary solution to ensure we don't constantly fill the disk with images from previous
            # runs, but one reporting in in place we should put together a more robust and comprehensive solution for
            # cleaning up images.
            self.images.clean_all()

            s.create_preflight()
            self._change_mode(Mode.PREFLIGHT)
            s.save_app()

        self.preflight.start()

        return self.preflight

    def _start_flight(self) -> flight.Runner:
        with self.datastore.session() as s:
            s.create_flight()
            self._change_mode(Mode.FLIGHT)
            s.save_app()

        return self.flight_runner

    def restart_flight(self):
        with self.datastore.session() as s:
            if s.app.mode != Mode.FLIGHT:
                msg = f"cannot restart flight if not in flight (current mode: {s.app.mode})"
                raise InvalidStateError(msg)

            if not s.flight.is_done:
                msg = "cannot restart flight if flight is not done"
                raise InvalidStateError(msg)

            return self._start_flight()

    # NOTE: This is only for testing purposes against the simulator.
    def internal_direct_start_flight(self) -> flight.Runner:
        # Initialize and confirm all feeders
        self.feeders.initialize_feeders()

        with self.datastore.session() as s:
            for feeder in s.job.feeders.values():
                feeder.is_confirmed = True
            s.save_job()

        # Setup pnp state
        self.pnp.set_homed()
        self.pnp.set_xy_calibrated()

        return self._start_flight()

    def exit_flight(self):
        with self.datastore.session() as s:
            if s.app.mode != Mode.FLIGHT:
                msg = f"cannot exit flight if not in flight mode (current mode: {s.app.mode})"
                raise InvalidStateError(msg)

            if s.flight.outcome is None:
                msg = "cannot exit flight if flight is not done"
                raise InvalidStateError(msg)

        self.log.info("exiting flight, returning to idle...")
        self._change_mode(Mode.IDLE)
