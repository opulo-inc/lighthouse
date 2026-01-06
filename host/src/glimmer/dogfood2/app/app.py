from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from glimmer.cameraio import ICameraIO
from glimmer.cameraio.cameraio import CameraIO
from glimmer.common import logging
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

from ..common.background import Scheduler, Schedulers
from .datastore import Datastore
from .feeders.dogtreat_feeders import DogtreatFeeders
from .feeders.feeder_services import FeederServices
from .feeders.photon_feeders import PhotonFeeders
from .settings import Settings, load_settings
from .setup_job.service import SetupJobService


@dataclass(kw_only=True, repr=False)
class App:
    settings: Settings

    machineio: IMachineIO
    cameraio: ICameraIO
    pnp: PickAndPlace
    datastore: Datastore
    feeders: FeederServices
    schedulers: Schedulers

    log: logging.Logger = field(init=False, default_factory=lambda: logging.prefix("app"))

    @classmethod
    def create(cls, config_dir: Path | None = None):
        log = logging.prefix("app.create")

        log.info("loading settings...")
        settings = load_settings(config_dir)

        log.info("creating services...")
        machineio = LumenMachineIO(settings=settings.machineio)
        cameraio = CameraIO(settings=settings.cameraio)
        pnp = PickAndPlace(
            motion=machineio.motion(),
            cameraio=cameraio,
            settings=settings.pnp,
        )

        schedulers = Schedulers()
        schedulers.add(
            Scheduler(
                name="fileio",
                concurrency=1,
            )
        )

        datastore = Datastore.create(
            settings.config_dir,
            scheduler=schedulers.get("fileio"),
        )

        feeders = FeederServices(
            job=datastore.job,
            services=[
                DogtreatFeeders(),
                PhotonFeeders(photonio=machineio.photonio()),
            ],
        )

        return cls(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
            datastore=datastore,
            feeders=feeders,
            schedulers=schedulers,
        )

    @contextmanager
    def lifespan(self):
        with ExitStack() as stack:
            stack.enter_context(self.schedulers)

            self.startup()

            yield

            self.shutdown()

    def startup(self):
        self.log.info("starting...")
        self.log.info("starting machineio...")
        self.machineio.startup()
        self.log.info("starting cameraio...")
        self.cameraio.startup()
        self.log.info("loading persistent data...")
        self.datastore.load()
        self.log.info("configuring feeders...")
        self.feeders.reconfigure_from_job()
        self.feeders.initialize()
        self.log.success("startup complete")

    def shutdown(self):
        # TODO: Save persistent data
        self.log.info("shutting down...")
        self.log.info("shutting down machineio...")
        self.machineio.shutdown()
        self.log.info("shutting down cameraio...")
        self.cameraio.shutdown()
        self.log.success("shutdown complete")

    def setup_job(self) -> SetupJobService:
        return SetupJobService(repo=self.datastore.job)
