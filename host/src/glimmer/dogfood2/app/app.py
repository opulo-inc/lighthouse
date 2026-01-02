from dataclasses import dataclass, field
from pathlib import Path

from glimmer.cameraio import ICameraIO
from glimmer.cameraio.cameraio import CameraIO
from glimmer.common import logging
from glimmer.dogfood2.app.setup_job.service import SetupJobService
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

from .datastore import Datastore
from .settings import Settings, load_settings


@dataclass(kw_only=True)
class App:
    settings: Settings

    machineio: IMachineIO
    cameraio: ICameraIO
    pnp: PickAndPlace
    datastore: Datastore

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
        datastore = Datastore.create(settings.config_dir)

        return cls(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
            datastore=datastore,
        )

    def startup(self):
        self.log.info("starting machineio...")
        self.machineio.startup()
        self.log.info("starting cameraio...")
        self.cameraio.startup()
        self.log.info("loading persistent data...")
        self.datastore.load()
        self.log.success("startup complete")

    def shutdown(self):
        # TODO: Save persistent data
        self.log.info("shutting down machineio...")
        self.machineio.shutdown()
        self.log.info("shutting down cameraio...")
        self.cameraio.shutdown()
        self.log.success("shutdown complete")

    def setup_job(self) -> SetupJobService:
        return SetupJobService(repo=self.datastore.job)
