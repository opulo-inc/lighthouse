# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, Literal, override

from glimmer import photonio
from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.dogfood.app.job import Feeder

from . import errors
from .types import FeedInfo, IDriver


@dataclass(kw_only=True, slots=True)
class PhotonDriver(IDriver):
    type: ClassVar[str] = "photon"

    photonio: photonio.PhotonIO

    def _validate(self, feeder: Feeder, criteria: Literal["initialize", "feed"]) -> Result[None, errors.FeederError]:
        if not feeder.is_enabled:
            return Err(errors.NotEnabledError(feeder.name))

        if feeder.type != "photon":
            return Err(errors.NotSupportedError(feeder.name, feeder.type, "photonio"))

        if feeder.photon_address <= 0:
            return Err(errors.InvalidConfigurationError(feeder.name, "photon_address must be 1 or greater"))

        if criteria == "initialize":
            return Ok(None)

        if feeder.feed_distance_mm < 0:
            return Err(
                errors.InvalidConfigurationError(
                    feeder.name, "feed_distance_mm must be set to a value greater than or equal to 0"
                )
            )

        return Ok(None)

    @override
    def initialize(self, feeder):
        if is_err(validation_err := self._validate(feeder, criteria="initialize")):
            return validation_err

        try:
            self.photonio.initialize(feeder.photon_address)
            return Ok(None)

        except photonio.PhotonError as err:
            return Err(
                errors.DriverError(
                    f"Failed to initialize photon feeder {feeder.name!r}",
                    err,
                )
            )

    @override
    def feed(self, feeder: Feeder):
        if is_err(validation_err := self._validate(feeder, criteria="feed")):
            return validation_err

        if feeder.pick_position is None:
            return Err(errors.InvalidConfigurationError(feeder.name, "pick position must be set"))

        distance_tenths_mm = int(feeder.feed_distance_mm * 10)

        try:
            result = self.photonio.feed(
                addr=feeder.photon_address,
                distance_tenths_mm=distance_tenths_mm,
                feed_attempts=3,
                feed_retry_interval=1,
            )
        except photonio.PhotonError as err:
            return Err(errors.DriverError(f"Failed to feed from {feeder.name!r}", err))

        if not result:
            return Err(
                errors.FeedError(
                    feeder.name,
                    feeder.part or "unknown",
                    result.value,
                )
            )

        return Ok(
            FeedInfo(
                feeder_type=feeder.type,
                feeder_name=feeder.name,
                part=feeder.part or "unknown",
                nozzle=feeder.nozzle,
                pick_position=feeder.pick_position,
                initial_rotation=feeder.initial_part_rotation,
            )
        )
