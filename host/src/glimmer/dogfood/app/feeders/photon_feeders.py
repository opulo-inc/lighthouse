# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This should eventually, maybe live over in `glimmer.pnp`.

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from glimmer.common.geometry import Vec3
from glimmer.photonio import PhotonFeederError, PhotonIO
from glimmer.photonio.types import FeedResult as PhotonFeedResult

if TYPE_CHECKING:
    # TODO: Remove this circular reference when revisiting the data model.
    from glimmer.dogfood.app.job.feeders_config import FeedersConfig


@dataclass(kw_only=True)
class PhotonFeeders:
    photonio: PhotonIO
    feeders: dict[str, PhotonFeeder] = field(default_factory=dict)

    def create_feeders(self, feeders_config: FeedersConfig):
        self.feeders.clear()

        for feeder_config in feeders_config.feeders.values():
            feeder = PhotonFeeder(
                photonio=self.photonio,
                name=feeder_config.name,
                part_name=feeder_config.part_name,
                photon_address=feeder_config.photon_address,
                feed_distance_mm=feeder_config.feed_distance_mm,
                is_enabled=feeder_config.is_enabled,
                pick_xyz=Vec3(feeder_config.pick_xyz) if feeder_config.pick_xyz is not None else None,
            )
            self.feeders[feeder_config.name] = feeder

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
    def enabled_but_not_ready_feeders(self) -> Generator[PhotonFeeder]:
        for feeder in self.enabled_feeders:
            if feeder.is_ready:
                continue
            yield feeder

    def feeder_for_part(self, part_name: str) -> PhotonFeeder | None:
        for feeder in self.enabled_feeders:
            if feeder.has_part(part_name):
                return feeder
        return None

    def feed_part(self, part_name: str) -> FeedResult:
        feeder = self.feeder_for_part(part_name)
        if feeder is None:
            # TODO: Use a more specific error here.
            msg = f"no feeders found for part {part_name}"
            raise RuntimeError(msg)

        return feeder.feed_part(part_name)


@dataclass(kw_only=True)
class PhotonFeeder:
    photonio: PhotonIO
    name: str
    part_name: str | None = None
    photon_address: int
    feed_distance_mm: float
    is_enabled: bool = True
    pick_xyz: Vec3 | None
    is_present_: bool = False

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

        addr = self.photon_address
        distance_tenths_mm = int(self.feed_distance_mm * 10)

        result = self.photonio.feed(
            addr=addr,
            distance_tenths_mm=distance_tenths_mm,
            feed_attempts=3,
            feed_retry_interval=1,
        )

        did_feed = result == PhotonFeedResult.success
        assert did_feed, f"feeder {self.name} did not successfully feed the part"

        return FeedResult(feeder_name=self.name, part_name=part_name, pick_xyz=self.pick_xyz)


@dataclass(kw_only=True, frozen=True)
class FeedResult:
    feeder_name: str
    part_name: str
    pick_xyz: Vec3
