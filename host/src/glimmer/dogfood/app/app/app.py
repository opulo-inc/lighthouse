# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field

from glimmer.cameraio import ICameraIO
from glimmer.dogfood.app.job import TOMLRepository as JobRepository
from glimmer.dogfood.app.preflight.adapters.machine_services import PreflightMachineServices
from glimmer.dogfood.app.preflight.preflight.repository import PreflightRepository
from glimmer.dogfood.app.preflight.preflight.service import PreflightService
from glimmer.machineio import IMachineIO
from glimmer.pnp import PickAndPlace

from .cameraio_image_publisher import CameraIOImagePublisher
from .feeder_services import AppFeederServices
from .preflight_job_persistence import PreflightJobPersistenceService
from .settings import Settings


@dataclass(kw_only=True, slots=True)
class App:
    settings: Settings
    cameraio: ICameraIO
    machineio: IMachineIO
    pnp: PickAndPlace
    job_repository: JobRepository

    # TODO: At some point it probably makes sense to do a single AppRepository
    preflight_repositiory: PreflightRepository = field(init=False, default_factory=PreflightRepository)

    feeder_services: AppFeederServices = field(init=False)
    image_publisher: CameraIOImagePublisher = field(init=False)

    def __post_init__(self):
        self.feeder_services = AppFeederServices.create(
            job_repository=self.job_repository,
            photonio=self.machineio.photonio(),
        )
        self.image_publisher = CameraIOImagePublisher(
            cameraio=self.cameraio,
        )
        PreflightJobPersistenceService(
            job_repository=self.job_repository,
            preflight_repository=self.preflight_repositiory,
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
        self.preflight_repositiory.new()

        self.feeder_services.update_feeders()

        return PreflightService(
            preflight_repository=self.preflight_repositiory,
            job=self.job_repository.get(),
            machine=PreflightMachineServices(
                pnp=self.pnp,
                feeders=self.feeder_services.feeders,
            ),
            image_publisher=self.image_publisher,
        )

    def start_flight(self):
        # TODO: Implement me. :)
        pass
