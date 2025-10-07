# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This should eventually, maybe live over in `glimmer.pnp`.

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood.framework.result import Err, Ok, Result
from glimmer.photonio import PhotonError, PhotonFeederError, PhotonFeedError, PhotonIO


@dataclass(kw_only=True, slots=True)
class PhotonFeeders:
    photonio: PhotonIO
    feeders: dict[str, PhotonFeeder] = field(init=False, default_factory=dict)

    def add_feeder(self, feeder: PhotonFeeder):
        self.feeders[feeder.name] = feeder

    def remove_feeder(self, name: str):
        self.feeders.pop(name, None)

    @property
    def are_all_enabled_feeders_ready(self):
        return all(f.is_ready for f in self.enabled_feeders)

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

    @property
    def ready_feeders(self) -> Generator[PhotonFeeder]:
        for feeder in self.feeders.values():
            if not feeder.is_ready:
                continue
            yield feeder

    def initialize_feeders(self):
        for feeder in self.enabled_feeders:
            feeder.initialize()

    def feeder_for_part(self, part_name: str) -> PhotonFeeder | None:
        for feeder in self.ready_feeders:
            if feeder.has_part(part_name):
                return feeder
        return None

    def feed_part(self, part_name: str) -> FeedResult:
        feeder = self.feeder_for_part(part_name)

        if feeder is None:
            return Err(PhotonError(summary=f"no feeders found for part {part_name}"))

        return feeder.feed_part(part_name)


@dataclass(kw_only=True, slots=True)
class PhotonFeeder:
    parent: Final[PhotonFeeders] = field(repr=False, hash=False)
    address: Final[int]

    name: str
    is_enabled: bool = True
    nozzle: str | None = None
    part_name: str | None = None
    pick_xyz: Vec3 | None = None
    feed_distance_mm: float

    is_present_: bool = field(default=False, init=False)

    def __post_init__(self):
        self.parent.add_feeder(self)

    @property
    def photonio(self) -> PhotonIO:
        return self.parent.photonio

    @property
    def is_ready(self) -> bool:
        return self.is_enabled and self.part_name is not None and self.pick_xyz is not None and self.is_present

    @property
    def is_present(self) -> bool:
        return self.is_present_

    def initialize(self) -> bool:
        try:
            self.photonio.initialize(addr=self.address)
        except PhotonFeederError:
            self.is_present_ = False
            return False

        self.is_present_ = True
        return True

    def has_part(self, part_name: str) -> bool:
        return self.part_name == part_name

    def feed_part(self, part_name: str) -> FeedResult:
        assert part_name == self.part_name, f"feeder {self.name} does not have part {part_name}"
        assert self.pick_xyz is not None, f"feeder {self.name} does not have pick location set"
        assert self.nozzle is not None, f"feeder {self.name} does not have a nozzle set"

        if self.feed_distance_mm <= 0:
            return Err(PhotonError(summary="distance_tenths_mm must be set to a value greater than 0"))

        addr = self.address
        distance_tenths_mm = int(self.feed_distance_mm * 10)

        try:
            result = self.photonio.feed(
                addr=addr,
                distance_tenths_mm=distance_tenths_mm,
                feed_attempts=3,
                feed_retry_interval=1,
            )
        except PhotonError as err:
            return Err(err)

        if not result:
            return Err(
                PhotonFeedError(
                    summary=f"Photon feeder {self.name} did not feed part {self.part_name} successfully: {result!r}",
                    result=result,
                    feeder_address=addr,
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


@dataclass(kw_only=True, frozen=True)
class FedPart:
    feeder_name: str
    part_name: str
    pick_xyz: Vec3
    nozzle: str


type FeedResult = Result[FedPart, PhotonError]
