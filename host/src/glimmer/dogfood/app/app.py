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
from glimmer.dogfood.app.repository import Mode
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

    log: logging.Logger = field(init=False, default_factory=lambda: logging.prefix("app"))

    images: managed_images.Manager = field(init=False)
    job: job.Service = field(init=False)
    preflight: preflight.Service = field(init=False)
    flight: flight.Service = field(init=False)
    flight_runner: flight.Runner = field(init=False)

    def __post_init__(self):
        self.images = managed_images.Manager(root=self.settings.state_path / "images")

        self.job = job.Service(job=self.datastore.job)

        self.preflight = preflight.Service(
            preflight=self.datastore.preflight,
            machine=preflight_machine.create_machine(
                pnp=self.pnp,
                feeders=self.feeders,
            ),
            image_saver=self.images,
        )

        self.flight = flight.Service(
            flight=self.datastore.flight,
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
        log = logging.prefix("app.create")

        log.info("loading settings...")
        settings = load_settings(config_path)

        return cls.create_with_settings(settings=settings)

    @classmethod
    def create_with_settings(
        cls,
        settings: Settings,
    ):
        log = logging.prefix("app.create")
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

        datastore = Datastore.create(
            settings.config_path,
            scheduler=schedulers.get("fileio"),
        )

        feeders_ = feeders.FeederServices(
            job=datastore.job,
            services=[
                feeders.DogtreatFeeders(),
                feeders.PhotonFeeders(photonio=machineio.photonio()),
            ],
        )

        return cls(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
            datastore=datastore,
            feeders=feeders_,
            schedulers=schedulers,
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
        self.log.info("configuring feeders...")
        self.feeders.reconfigure_from_job()
        self.feeders.initialize()

        yield

    def _change_mode(self, new_mode: Mode):
        app = self.datastore.app.get()
        app.mode = new_mode
        self.datastore.app.save()

    def _setup_events(self):
        ds = self.datastore

        def handle_preflight_new():
            self.log.info("changing mode to preflight...")
            self._change_mode(Mode.PREFLIGHT)

        ds.preflight.on_new.add_listener(handle_preflight_new)

        def handle_preflight_done(outcome: preflight.model.Outcome):
            match outcome:
                case preflight.model.Outcome.COMPLETED:
                    self.log.info("preflight completed, starting flight...")
                    self.start_flight()
                case preflight.model.Outcome.CANCELLED:
                    self.log.info("preflight cancelled, returning to idle...")
                    self._change_mode(Mode.IDLE)
                case preflight.model.Outcome.NOT_DONE:
                    return

        ds.preflight.on_done.add_listener(handle_preflight_done)

        def handle_flight_new():
            self.log.info("changing mode to flight...")
            self._change_mode(Mode.FLIGHT)

        ds.flight.on_new.add_listener(handle_flight_new)

        def handle_flight_done(outcome: flight.models.Outcome):
            self.log.info("flight done, returning to idle...")
            self._change_mode(Mode.IDLE)

        ds.flight.on_done.add_listener(handle_flight_done)

    def start_preflight(self) -> preflight.Service:
        self.datastore.preflight.new()
        self.preflight.start()
        return self.preflight

    def start_flight(self) -> flight.Runner:
        self.datastore.flight.new()
        return self.flight_runner
