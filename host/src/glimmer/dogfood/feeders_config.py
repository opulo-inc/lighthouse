# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common.geometry.vec3 import Vec3Like


@dataclass
class FeedersConfig:
    feeders: dict[str, FeederConfig] = field(default_factory=dict)

    @classmethod
    def create_from_tomldata(cls, data: dict):
        inst = cls()

        for feeder_data in data.get("feeders", []):
            feeder = FeederConfig(**feeder_data)
            inst.feeders[feeder.name] = feeder

        return inst


@dataclass
class FeederConfig:
    name: str
    photon_address: int
    is_enabled: bool = True
    part_name: str | None = None
    pick_xyz: Vec3Like | None = None
    feed_distance_mm: int = 0
