# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This should eventually, maybe live over in `glimmer.pnp`.

from __future__ import annotations

from collections.abc import Iterable
from contextlib import suppress
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.itertools_ext import first
from glimmer.common.result import Err, Ok, Result
from glimmer.photonio import PhotonError, PhotonFeederError, PhotonFeedError, PhotonIO


@dataclass(kw_only=True, slots=True)
class PhotonFeeders:
    photonio: PhotonIO

    _feeders: dict[int, PhotonFeeder] = field(init=False, default_factory=dict)

    @property
    def feeders(self) -> Iterable[PhotonFeeder]:
        yield from self._feeders.values()

    @property
    def enabled_feeders(self) -> Iterable[PhotonFeeder]:
        return filter(lambda f: f.is_enabled, self.feeders)

    @property
    def present_feeders(self) -> Iterable[PhotonFeeder]:
        return filter(lambda f: f.is_present, self.feeders)

    @property
    def ready_feeders(self) -> Iterable[PhotonFeeder]:
        return filter(lambda f: f.is_ready, self.feeders)

    def get(self, address_or_name: int | str) -> PhotonFeeder:
        match address_or_name:
            case int() as address:
                return self.get_by_address(address)
            case str() as name:
                return self.get_by_name(name)

    def get_by_address(self, address: int) -> PhotonFeeder:
        return self._feeders[address]

    def get_by_name(self, name: str) -> PhotonFeeder:
        for feeder in self.feeders:
            if feeder.name == name:
                return feeder
        msg = f"No feeder named {name} found"
        raise KeyError(msg)

    def get_by_part(self, part_name: str) -> Iterable[PhotonFeeder]:
        return filter(lambda f: f.has_part(part_name), self.ready_feeders)

    def add(self, feeder: PhotonFeeder):
        self._feeders[feeder.address] = feeder

    def remove(self, name_or_address: int | str):
        match name_or_address:
            case int() as address:
                self._feeders.pop(address, None)
            case str() as name:
                with suppress(KeyError):
                    feeder = self.get_by_name(name)
                    self._feeders.pop(feeder.address, None)

    def initialize_feeders(self):
        for feeder in self.enabled_feeders:
            feeder.initialize()

    def feed_part(self, part_name: str) -> FeedResult:
        feeders = list(self.get_by_part(part_name))

        if not feeders:
            return Err(PhotonError(summary=f"no feeders found for part {part_name}"))

        feeder = first(feeders)

        return feeder.feed_part(part_name)


@dataclass(kw_only=True, slots=True)
class PhotonFeeder:
    parent: Final[PhotonFeeders] = field(repr=False, hash=False)
    address: Final[int]

    name: str = ""
    is_enabled: bool = True
    nozzle: str | None = None
    part: str | None = None
    pick_xyz: Vec3 | None = None
    feed_distance_mm: float = 4

    is_present_: bool = field(default=False, init=False)

    def __post_init__(self):
        self.parent.add(self)

        if self.name == "":
            self.name = f"photon:{self.address}"

    @property
    def photonio(self) -> PhotonIO:
        return self.parent.photonio

    @property
    def is_ready(self) -> bool:
        return self.is_enabled and self.part is not None and self.pick_xyz is not None and self.is_present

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
        return self.part == part_name

    def feed_part(self, part_name: str) -> FeedResult:
        assert part_name == self.part, f"feeder {self.name} does not have part {part_name}"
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
                    summary=f"Photon feeder {self.name} did not feed part {self.part} successfully: {result!r}",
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
