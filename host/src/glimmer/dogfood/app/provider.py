# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass

from glimmer.cameraio import ICameraIO
from glimmer.machineio import IMachineIO
from glimmer.photonio import PhotonIO
from glimmer.pnp import PickAndPlace

from .feeders.photon_feeders import PhotonFeeders
from .job import TOMLRepository as JobRepository
from .preflight.adapters.machine_services import PreflightMachineServices
from .preflight.preflight.factories import create_preflight_service
from .preflight.preflight.service import PreflightService
from .settings import Settings

# TODO: This should be renamed to `AppService`


@dataclass(kw_only=True, slots=True, frozen=True)
class AppProvider:
    settings: Settings
    pnp: PickAndPlace
    cameraio: ICameraIO
    machineio: IMachineIO
    photonio: PhotonIO
    photon_feeders: PhotonFeeders
    job_repository: JobRepository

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
            photonio=machineio.photonio(),
            photon_feeders=PhotonFeeders(photonio=machineio.photonio()),
            # TODO: This is probably not the best place to load the job.toml
            job_repository=JobRepository.create_and_load(path=settings.config_dir / "job.toml"),
        )

        # TODO: Photon feeders adapter?

    def create_preflight_service(self) -> PreflightService:
        machine_services = PreflightMachineServices(
            pnp=self.pnp,
            feeders=self.photon_feeders,
        )

        return create_preflight_service(
            job_repository=self.job_repository,
            machine_services=machine_services,
        )

    def create_flight_service(self):
        # TODO: Implement me. :)
        pass
