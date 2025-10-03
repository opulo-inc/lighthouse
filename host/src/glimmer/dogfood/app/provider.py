# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass

from glimmer.cameraio import ICameraIO
from glimmer.dogfood.app.config.job_config import JobConfig
from glimmer.dogfood.app.feeders.adapters import ConfigAdapter
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.app.settings import Settings
from glimmer.machineio import IMachineIO
from glimmer.photonio import PhotonIO
from glimmer.pnp import PickAndPlace


@dataclass(kw_only=True, slots=True, frozen=True)
class AppProvider:
    settings: Settings
    pnp: PickAndPlace
    cameraio: ICameraIO
    machineio: IMachineIO
    photonio: PhotonIO
    photon_feeders: PhotonFeeders

    @classmethod
    def create(cls, settings: Settings, pnp: PickAndPlace, cameraio: ICameraIO, machineio: IMachineIO):
        return cls(
            settings=settings,
            pnp=pnp,
            cameraio=cameraio,
            machineio=machineio,
            photonio=machineio.photonio(),
            photon_feeders=PhotonFeeders(photonio=machineio.photonio()),
        )

    def update_photon_feeders(self, config: JobConfig):
        adapter = ConfigAdapter(config=config, photon_feeders=self.photon_feeders)
        adapter.update_photon_feeders()
