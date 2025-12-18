# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field

from glimmer.cameraio import ICameraIO
from glimmer.dogfood.app.cameraio_image_publisher import CameraIOImagePublisher
from glimmer.dogfood.app.feeder_services import AppFeederServices
from glimmer.machineio import IMachineIO
from glimmer.pnp import PickAndPlace

from .job import TOMLRepository as JobRepository
from .preflight.adapters.machine_services import PreflightMachineServices
from .preflight.preflight.service import PreflightService
from .settings import Settings


@dataclass(kw_only=True, slots=True)
class App:
    settings: Settings
    cameraio: ICameraIO
    machineio: IMachineIO
    pnp: PickAndPlace
    job_repository: JobRepository

    feeder_services: AppFeederServices = field(init=False)
    image_publisher: CameraIOImagePublisher = field(init=False)

    preflight: PreflightService | None = field(init=False, default=None)

    def __post_init__(self):
        self.feeder_services = AppFeederServices.create(
            job_repository=self.job_repository,
            photonio=self.machineio.photonio(),
        )
        self.image_publisher = CameraIOImagePublisher(
            cameraio=self.cameraio,
        )

    @classmethod
    def create(
        cls,
        settings: Settings,
        pnp: PickAndPlace,
        cameraio: ICameraIO,
        machineio: IMachineIO,
    ):
        return cls(
            settings=settings,
            pnp=pnp,
            cameraio=cameraio,
            machineio=machineio,
            job_repository=JobRepository(path=settings.config_dir / "job.toml"),
        )

        # TODO: Photon feeders adapter?

    def start(self):
        # TODO: At some point we should let the user load a specific job through the UI, but for now, this works.
        self.job_repository.load()

    def start_preflight(self) -> PreflightService:
        if self.preflight is not None:
            self.preflight.cancel()

        self.feeder_services.update_feeders()

        self.preflight = PreflightService.create_with_persistence(
            job_repository=self.job_repository,
            machine=PreflightMachineServices(
                pnp=self.pnp,
                feeders=self.feeder_services.feeders,
            ),
            image_publisher=self.image_publisher,
        )

        return self.preflight

    def start_flight(self):
        # TODO: Implement me. :)
        pass
