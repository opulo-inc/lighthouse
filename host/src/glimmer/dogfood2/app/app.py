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
from glimmer.dogfood2.common.background import Scheduler, Schedulers
from glimmer.dogfood2.common.lifespan import StartupShutdownLifespan, lifespan
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

from . import feeders, preflight, preflight_machine
from .datastore import Datastore
from .settings import Settings, load_settings
from .setup_job.service import SetupJobService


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

    preflight: preflight.Service = field(init=False)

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

    def __post_init__(self):
        self.preflight = preflight.Service(
            repository=self.datastore.preflight,
            machine=preflight_machine.create_machine(
                pnp=self.pnp,
                feeders=self.feeders,
            ),
        )

    def lifespan(self):
        self.log.info("starting...")

        with lifespan(
            self.schedulers,
            StartupShutdownLifespan(self.machineio),
            StartupShutdownLifespan(self.cameraio),
            self._persistence_lifespan,
            self._feeders_lifespan,
        ):
            self.log.success("startup complete")

            try:
                yield
            finally:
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

    def setup_job(self) -> SetupJobService:
        return SetupJobService(repo=self.datastore.job)

    def start_preflight(self) -> preflight.Service:
        self.datastore.preflight.new()
        self.preflight.start()
        return self.preflight
