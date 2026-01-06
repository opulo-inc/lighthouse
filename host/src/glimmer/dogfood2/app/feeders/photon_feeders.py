# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This should eventually, maybe live over in `glimmer.pnp`.

from __future__ import annotations

from collections.abc import Iterable
from contextlib import suppress
from dataclasses import dataclass, field
from typing import ClassVar, Final, override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood2.app.job import Feeder as JobFeeder
from glimmer.photonio import PhotonError, PhotonFeederError, PhotonFeedError, PhotonIO

from .feeder_service import BaseFeederService
from .values import FedPart, FeederInfo, FeedResult, NoFeederForPartError


@dataclass(kw_only=True, slots=True)
class PhotonFeeders(BaseFeederService):
    feeder_type: ClassVar[str] = "photon"

    photonio: PhotonIO

    _feeders: dict[str, _PhotonFeeder] = field(init=False, default_factory=dict)

    # Queries

    @override
    def has_feeder(self, feeder_name: str) -> bool:
        return feeder_name in self._feeders

    @override
    def get_feeder(self, feeder_name: str) -> FeederInfo:
        return self._feeders[feeder_name].info

    @override
    def list_feeders(self) -> Iterable[FeederInfo]:
        for feeder in self._feeders.values():
            yield feeder.info

    def _by_address(self, address: int) -> _PhotonFeeder:
        for feeder in self._feeders.values():
            if feeder.address == address:
                return feeder
        raise KeyError()

    # Mutators

    @override
    def set_feeder_enabled(self, feeder_name, *, is_enabled: bool):
        self._feeders[feeder_name].is_enabled = is_enabled

    @override
    def set_feeder_position(self, feeder_name, position):
        self._feeders[feeder_name].pick_position = position

    # Actions

    @override
    def reconfigure(self, feeders):
        feeders = [feeder for feeder in feeders if feeder.type == "photon"]
        incoming = {f.photon_address for f in feeders}
        existing = {f.address for f in self._feeders.values()}

        removed = existing.difference(incoming)

        for address in removed:
            self._remove(address)

        for feeder in feeders:
            self._update_one(feeder)

    def _update_one(self, feeder: JobFeeder):
        photon_feeder = None

        with suppress(KeyError):
            photon_feeder = self._by_address(feeder.photon_address)

        if not photon_feeder:
            photon_feeder = _PhotonFeeder(
                parent=self,
                address=feeder.photon_address,
            )
            self._add(photon_feeder)

        photon_feeder.name = feeder.name
        photon_feeder.is_enabled = feeder.is_enabled
        photon_feeder.nozzle = feeder.nozzle
        photon_feeder.part_name = feeder.part
        photon_feeder.pick_position = feeder.pick_position
        photon_feeder.feed_distance_mm = feeder.feed_distance_mm

    def _add(self, feeder: _PhotonFeeder):
        self._feeders[feeder.name] = feeder

    def _remove(self, feeder_name_or_address: int | str):
        match feeder_name_or_address:
            case str() as name:
                self._feeders.pop(name, None)
            case int() as address:
                self._remove(self._by_address(address).name)

    @override
    def initialize(self):
        for feeder in self._feeders.values():
            feeder.is_present = False

    @override
    def initialize_feeder(self, feeder_name):
        feeder = self._feeders[feeder_name]
        feeder.initialize()
        return feeder.info

    @override
    def initialize_feeders(self) -> Iterable[FeederInfo]:
        for feeder in self._feeders.values():
            feeder.initialize()
            yield feeder.info

    @override
    def check_feeder_presence(self, feeder_name):
        return self.initialize_feeder(feeder_name)

    @override
    def feed_part(self, part_name, *, feeder_name=None):
        if feeder_name is not None:
            feeders = [self._feeders[feeder_name]]
        else:
            feeders = self._feeders.values()

        for feeder in feeders:
            if not feeder.is_ready or feeder.part_name != part_name:
                continue

            return feeder.feed()

        return Err(NoFeederForPartError(part_name))


@dataclass(kw_only=True, slots=True)
class _PhotonFeeder:
    parent: Final[PhotonFeeders] = field(repr=False, hash=False)
    address: Final[int]

    name: str = ""
    is_enabled: bool = True
    nozzle: str | None = None
    part_name: str | None = None
    pick_position: Vec3 | None = None
    feed_distance_mm: float = 4
    is_present: bool = field(default=False, init=False)

    def __post_init__(self):
        if self.name == "":
            self.name = f"photon:{self.address}"
        self.parent._add(self)  # pyright: ignore[reportPrivateUsage]

    @property
    def photonio(self) -> PhotonIO:
        return self.parent.photonio

    @property
    def info(self) -> FeederInfo:
        return FeederInfo(
            type=self.parent.feeder_type,
            name=self.name,
            part_name=self.part_name,
            pick_position=self.pick_position,
            is_enabled=self.is_enabled,
            is_present=self.is_present,
            is_initialized=self.is_present,
        )

    @property
    def is_ready(self) -> bool:
        return self.is_enabled and self.part_name is not None and self.pick_position is not None and self.is_present

    def initialize(self) -> bool:
        if not self.is_enabled:
            return False

        try:
            self.photonio.initialize(addr=self.address)
        except PhotonFeederError:
            self.is_present = False
            return False

        self.is_present = True
        return True

    def has_part(self, part_name: str) -> bool:
        return self.part_name == part_name

    def feed(self) -> FeedResult:
        assert self.is_enabled is not False, f"feeder {self.name} must be enabled"
        assert self.part_name is not None, f"feeder {self.name} does not have a part assigned"
        assert self.pick_position is not None, f"feeder {self.name} does not have pick location set"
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
                feeder_type="photon",
                feeder_name=self.name,
                part_name=self.part_name,
                pick_position=self.pick_position,
            )
        )
