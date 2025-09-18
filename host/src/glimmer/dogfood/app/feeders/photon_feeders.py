# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This should eventually, maybe live over in `glimmer.pnp`.

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass, field

from glimmer.common.geometry import Vec3
from glimmer.dogfood.framework.result import Err, Ok, Result
from glimmer.photonio import PhotonFeederError, PhotonIO
from glimmer.photonio.types import PhotonError


@dataclass(kw_only=True, slots=True)
class PhotonFeeders:
    photonio: PhotonIO
    feeders: dict[str, PhotonFeeder] = field(init=False, default_factory=dict)

    def update_from_config(self, configs: dict[str, PhotonFeederConfig]):
        existing = set(self.feeders.keys())
        incoming = set(configs.keys())

        removed = existing.difference(incoming)
        added = incoming.difference(existing)
        updated = existing.intersection(incoming)

        for name in removed:
            self.remove_feeder(name)

        for name in added:
            self.create_feeder(config=configs[name])

        for name in updated:
            self.feeders[name].update_from_config(configs[name])

    def create_feeder(self, config: PhotonFeederConfig):
        feeder = PhotonFeeder.create_from_config(parent=self, config=config)
        self.add_feeder(feeder)

    def add_feeder(self, feeder: PhotonFeeder):
        self.feeders[feeder.name] = feeder

    def remove_feeder(self, name: str):
        self.feeders.pop(name, None)

    @property
    def is_ready(self):
        return all(f.is_ready for f in self.enabled_feeders)

    def initialize_feeders(self):
        for feeder in self.enabled_feeders:
            feeder.initialize()

    @property
    def enabled_feeders(self) -> Generator[PhotonFeeder]:
        for feeder in self.feeders.values():
            if not feeder.is_enabled:
                continue
            yield feeder

    @property
    def present_feeders(self) -> Generator[PhotonFeeder]:
        for feeder in self.feeders.values():
            if feeder.is_present:
                yield feeder

    def feeder_for_part(self, part_name: str) -> PhotonFeeder | None:
        for feeder in self.enabled_feeders:
            if feeder.has_part(part_name):
                return feeder
        return None

    def feed_part(self, part_name: str) -> FeedResult:
        feeder = self.feeder_for_part(part_name)

        if feeder is None:
            return Err(PhotonError(f"no feeders found for part {part_name}"))

        return feeder.feed_part(part_name)


@dataclass(kw_only=True, slots=True)
class PhotonFeeder:
    photonio: PhotonIO
    name: str
    photon_address: int
    is_enabled: bool = True
    nozzle: str | None
    part_name: str | None
    pick_xyz: Vec3 | None
    feed_distance_mm: float

    is_present_: bool = field(default=False, init=False)

    @classmethod
    def create_from_config(cls, parent: PhotonFeeders, config: PhotonFeederConfig):
        return cls(
            photonio=parent.photonio,
            name=config.name,
            photon_address=config.photon_address,
            is_enabled=config.is_enabled,
            part_name=config.part_name,
            nozzle=config.nozzle,
            pick_xyz=config.pick_xyz,
            feed_distance_mm=config.feed_distance_mm,
        )

    def update_from_config(self, config: PhotonFeederConfig):
        self.name = config.name

        if self.photon_address != config.photon_address:
            self.photon_address = config.photon_address
            self.is_present_ = False

        self.is_enabled = config.is_enabled
        self.part_name = config.part_name
        self.nozzle = config.nozzle
        self.pick_xyz = config.pick_xyz
        self.feed_distance_mm = config.feed_distance_mm

    def initialize(self) -> bool:
        try:
            self.photonio.initialize(addr=self.photon_address)
        except PhotonFeederError:
            self.is_present_ = False
            return False

        self.is_present_ = True
        return True

    @property
    def is_ready(self) -> bool:
        return self.is_enabled and self.part_name is not None and self.pick_xyz is not None and self.is_present

    @property
    def is_present(self) -> bool:
        return self.is_present_

    def has_part(self, part_name: str) -> bool:
        return self.part_name == part_name

    def feed_part(self, part_name: str) -> FeedResult:
        assert part_name == self.part_name, f"feeder {self.name} does not have part {part_name}"
        assert self.pick_xyz is not None, f"feeder {self.name} does not have pick location set"
        assert self.nozzle is not None, f"feeder {self.name} does not have a nozzle set"

        addr = self.photon_address
        distance_tenths_mm = int(self.feed_distance_mm * 10)

        result = self.photonio.feed(
            addr=addr,
            distance_tenths_mm=distance_tenths_mm,
            feed_attempts=3,
            feed_retry_interval=1,
        )

        if not result:
            return Err(
                result.as_error(
                    f"Photon feeder {self.name} did not feed part {self.part_name} successfully: {result!r}"
                )
            )

        return Ok(
            FedPart(
                feeder_name=self.name,
                part_name=part_name,
                pick_xyz=self.pick_xyz,
                nozzle=self.nozzle,
            )
        )


@dataclass(kw_only=True, slots=True)
class PhotonFeederConfig:
    name: str
    photon_address: int
    is_enabled: bool = True
    part_name: str | None = None
    pick_xyz: Vec3 | None = None
    feed_distance_mm: int = 0
    nozzle: str | None = None


@dataclass(kw_only=True, frozen=True)
class FedPart:
    feeder_name: str
    part_name: str
    pick_xyz: Vec3
    nozzle: str


type FeedResult = Result[FedPart, PhotonError]
