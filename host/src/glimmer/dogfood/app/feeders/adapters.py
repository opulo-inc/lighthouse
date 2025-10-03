# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass

import glimmer.dogfood.app.config

from .photon_feeders import PhotonFeeder, PhotonFeeders


@dataclass(kw_only=True, slots=True)
class ConfigAdapter:
    config: glimmer.dogfood.app.config.JobConfig
    photon_feeders: PhotonFeeders

    def update_photon_feeders(self):
        config = self.config
        photon_feeders = self.photon_feeders
        existing = set(photon_feeders.feeders.keys())
        incoming = set(config.feeders.keys())

        removed = existing.difference(incoming)
        added = incoming.difference(existing)
        updated = existing.intersection(incoming)

        for name in removed:
            photon_feeders.remove_feeder(name)

        for name in [*added, *updated]:
            feeder_config = config.feeders[name]

            if feeder_config.part_name is not None:
                nozzle = config.parts[feeder_config.part_name].nozzle
            else:
                nozzle = None

            PhotonFeeder(
                parent=photon_feeders,
                address=feeder_config.photon_address,
                name=feeder_config.name,
                is_enabled=feeder_config.is_enabled,
                nozzle=nozzle,
                part_name=feeder_config.part_name,
                pick_xyz=feeder_config.pick_xyz,
                feed_distance_mm=feeder_config.feed_distance_mm,
            )
