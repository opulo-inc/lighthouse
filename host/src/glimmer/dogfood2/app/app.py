from dataclasses import dataclass, field
from pathlib import Path

from glimmer.cameraio import ICameraIO
from glimmer.cameraio.cameraio import CameraIO
from glimmer.common import logging
from glimmer.dogfood.app.job import TOMLRepository as JobRepository
from glimmer.machineio import IMachineIO
from glimmer.machineio.lumen_machineio import LumenMachineIO
from glimmer.pnp import PickAndPlace

from .settings import Settings, load_settings


@dataclass(kw_only=True)
class App:
    settings: Settings

    machineio: IMachineIO
    cameraio: ICameraIO
    pnp: PickAndPlace

    job_repo: JobRepository = field(init=False)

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

        return cls(
            settings=settings,
            machineio=machineio,
            cameraio=cameraio,
            pnp=pnp,
        )

    def startup(self):
        self.log.info("starting machineio...")
        self.machineio.startup()
        self.log.info("starting cameraio...")
        self.cameraio.startup()

    def shutdown(self):
        self.log.info("shutting down machineio...")
        self.machineio.shutdown()
        self.log.info("shutting down cameraio...")
        self.cameraio.shutdown()
